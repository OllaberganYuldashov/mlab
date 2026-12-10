"""GRD-06, GRD-07 (#307): sertifikatni ochiq tekshirish va bekor qilish.

- `GET /api/certificates/verify/{token}` — autentifikatsiyasiz: haqiqiy yoki bekor qilingan, kimga
  (FIO), qaysi kurs, o'qituvchi va qachon berilgan. Hemis ID, ball va bekor qilish sababi
  chiqmaydi. Noma'lum yoki noto'g'ri shakldagi kalit — bir xil 404. IP bo'yicha cheklov
  (`CERTIFICATE_VERIFY_RATE`).
- Bekor qilish — Django Admin'da (SRS 7: admin interfeysi — Django Admin), admin va super admin,
  sabab majburiy, audit jurnaliga yoziladi; bekor qilingan sertifikat qayta o'zgarmaydi.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator

import pytest
from django.core.cache import cache
from django.test import Client, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import Action, AuditLog
from apps.certificates import pdf, service
from apps.certificates.models import Certificate
from config.observability import JsonFormatter
from tests.accounts.factories import make_user
from tests.certificates.test_grd_05_certificate import _confirm
from tests.labs.test_lab_05_autosave import _approved

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _cert() -> Certificate:
    lab = _approved()
    _confirm(lab, "96.00")
    return Certificate.objects.get(student=lab.student)


def _verify_url(token: str) -> str:
    return f"/api/certificates/verify/{token}"


def _staff(role: Role) -> User:
    return make_user(role=role, direction=None, is_superuser=role == Role.SUPER_ADMIN)


def _admin_client(user: User) -> Client:
    client = Client()
    client.force_login(user)
    return client


def _change_url(cert: Certificate) -> str:
    return f"/admin/certificates/certificate/{cert.pk}/change/"


# --- GRD-06: ochiq tekshirish -------------------------------------------------------------------


def test_grd_06_anonymous_sees_valid_certificate_without_hemis_id() -> None:
    cert = _cert()
    res = APIClient().get(_verify_url(cert.token))
    assert res.status_code == 200, res.content
    body = res.json()
    assert body == {
        "status": "valid",
        "number": cert.number,
        "full_name": cert.full_name,
        "course": cert.course_title,
        "instructor": cert.instructor_name,
        "issued_at": body["issued_at"],
        "revoked_at": None,
    }
    assert body["issued_at"].startswith(timezone.localtime(cert.issued_at).date().isoformat())
    raw = res.content.decode()
    assert cert.student.hemis_id not in raw
    assert "score" not in body
    assert res["Cache-Control"] == "no-store"
    assert res["X-Robots-Tag"] == "noindex"


def test_grd_06_qr_path_matches_verify_endpoint_token() -> None:
    cert = _cert()
    token = pdf.verify_path(cert).rsplit("/", 1)[-1]
    assert APIClient().get(_verify_url(token)).status_code == 200


@pytest.mark.parametrize(
    "token",
    ["x" * 32, "short", "a" * 65, "bad%20token%20value%20here!!"],
)
def test_grd_06_unknown_or_malformed_token_is_404(token: str) -> None:
    _cert()
    res = APIClient().get(_verify_url(token))
    assert res.status_code == 404
    assert "number" not in res.json()


def test_grd_06_number_is_not_a_verify_key() -> None:
    """Raqam sertifikatda ochiq yozilgan — u bilan tekshirib bo'lmaydi (faqat QR kaliti)."""
    cert = _cert()
    assert APIClient().get(_verify_url(cert.number)).status_code == 404


def test_grd_06_token_is_unguessable() -> None:
    cert = _cert()
    assert len(cert.token) >= 32  # token_urlsafe(24) — 192 bit
    assert cert.token not in cert.number


def test_grd_06_verify_is_rate_limited_by_ip() -> None:
    cert = _cert()
    with override_settings(CERTIFICATE_VERIFY_RATE="2/minute"):
        client = APIClient()
        assert client.get(_verify_url(cert.token), REMOTE_ADDR="10.9.0.1").status_code == 200
        assert client.get(_verify_url("y" * 32), REMOTE_ADDR="10.9.0.1").status_code == 404
        assert client.get(_verify_url(cert.token), REMOTE_ADDR="10.9.0.1").status_code == 429
        assert client.get(_verify_url(cert.token), REMOTE_ADDR="10.9.0.2").status_code == 200


def test_grd_06_logged_in_user_gets_same_public_answer() -> None:
    cert = _cert()
    client = APIClient()
    client.force_authenticate(make_user())  # begona talaba
    res = client.get(_verify_url(cert.token))
    assert res.status_code == 200
    assert res.json()["number"] == cert.number


def test_grd_06_verify_rejects_write_methods() -> None:
    cert = _cert()
    assert APIClient().post(_verify_url(cert.token), {}).status_code == 405


def test_grd_06_token_not_in_request_log(caplog: pytest.LogCaptureFixture) -> None:
    """Kalit loglarga tushmaydi: o'z yozuvimizda yo'q, Django `Not Found: <yo'l>` — formatter."""
    cert = _cert()
    with caplog.at_level(logging.INFO):
        APIClient().get(_verify_url(cert.token))
        APIClient().get(_verify_url("z" * 40))
    lines = "\n".join(JsonFormatter().format(r) for r in caplog.records)
    assert cert.token not in lines
    assert "z" * 40 not in lines
    assert "certificates/verify/[REDACTED]" in lines
    ours = [r for r in caplog.records if r.getMessage() == "certificate.verify"]
    assert [getattr(r, "result", None) for r in ours] == ["found", "not_found"]
    assert all(cert.token not in str(r.__dict__) for r in ours)


# --- GRD-07: bekor qilish ------------------------------------------------------------------------


def test_grd_07_revoked_certificate_shows_revoked_without_reason() -> None:
    cert = _cert()
    admin = _staff(Role.ADMIN)
    service.revoke(cert.pk, actor=admin, reason="Akademik halollik buzilishi aniqlandi")
    res = APIClient().get(_verify_url(cert.token))
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "revoked"
    assert body["revoked_at"] is not None
    assert "halollik" not in res.content.decode()  # sabab ochiq sahifada ko'rinmaydi


def test_grd_07_revoke_is_audited_and_blocks_pdf() -> None:
    cert = _cert()
    admin = _staff(Role.ADMIN)
    revoked = service.revoke(cert.pk, actor=admin, reason="  Xato tasdiqlangan ball  ")
    assert revoked.revoked_at is not None
    assert revoked.revoke_reason == "Xato tasdiqlangan ball"
    log = AuditLog.objects.get(action=Action.CERTIFICATE_REVOKED)
    assert log.actor == admin
    assert log.target_type == "certificates.certificate"
    assert log.target_id == str(cert.pk)
    assert log.before == {"revoked": False}
    assert log.after["revoked"] is True
    assert "reason" not in log.after  # erkin matn — faqat uzunlik va xesh
    assert log.after["text_length"] == len("Xato tasdiqlangan ball")
    student = APIClient()
    student.force_authenticate(cert.student)
    assert student.get(f"/api/me/certificates/{cert.number}.pdf").status_code == 404
    listed = student.get("/api/me/certificates").json()
    assert listed[0]["revoked"] is True


def test_grd_07_revoke_twice_is_rejected_and_not_reaudited() -> None:
    cert = _cert()
    admin = _staff(Role.ADMIN)
    service.revoke(cert.pk, actor=admin, reason="Birinchi sabab")
    first = Certificate.objects.get(pk=cert.pk)
    with pytest.raises(service.AlreadyRevokedError):
        service.revoke(cert.pk, actor=admin, reason="Ikkinchi sabab")
    again = Certificate.objects.get(pk=cert.pk)
    assert again.revoked_at == first.revoked_at
    assert again.revoke_reason == "Birinchi sabab"
    assert AuditLog.objects.filter(action=Action.CERTIFICATE_REVOKED).count() == 1


@pytest.mark.parametrize("reason", ["", "   ", "\n\t"])
def test_grd_07_revoke_requires_reason(reason: str) -> None:
    cert = _cert()
    with pytest.raises(ValueError, match="sabab"):
        service.revoke(cert.pk, actor=_staff(Role.ADMIN), reason=reason)
    assert Certificate.objects.get(pk=cert.pk).revoked_at is None
    assert not AuditLog.objects.filter(action=Action.CERTIFICATE_REVOKED).exists()


def test_grd_07_admin_revokes_in_django_admin() -> None:
    cert = _cert()
    admin = _staff(Role.ADMIN)
    client = _admin_client(admin)
    page = client.get(_change_url(cert))
    assert page.status_code == 200
    html = page.content.decode()
    assert "revoke_reason" in html
    assert cert.token not in html  # QR kaliti admin sahifasida ham ko'rinmaydi
    response = client.post(_change_url(cert), {"revoke_reason": "Hujjat xato berilgan"})
    assert response.status_code == 302, response.content.decode()[:2000]
    cert.refresh_from_db()
    assert cert.revoked_at is not None
    assert cert.revoke_reason == "Hujjat xato berilgan"
    assert AuditLog.objects.filter(action=Action.CERTIFICATE_REVOKED, actor=admin).count() == 1


def test_grd_07_admin_form_requires_reason() -> None:
    cert = _cert()
    response = _admin_client(_staff(Role.ADMIN)).post(_change_url(cert), {"revoke_reason": "  "})
    assert response.status_code == 200  # forma xato bilan qaytadi
    cert.refresh_from_db()
    assert cert.revoked_at is None


def test_grd_07_admin_cannot_tamper_other_fields() -> None:
    """Formada faqat sabab: FIO, ball, kalit kabi maydonlarni POST orqali o'zgartirib bo'lmaydi."""
    cert = _cert()
    original = (cert.full_name, cert.score, cert.token, cert.number)
    _admin_client(_staff(Role.ADMIN)).post(
        _change_url(cert),
        {
            "revoke_reason": "Sabab",
            "full_name": "Boshqa Odam",
            "score": "100",
            "token": "x" * 32,
            "number": "MLAB-2026-AAAAAAAA",
        },
    )
    cert.refresh_from_db()
    assert (cert.full_name, cert.score, cert.token, cert.number) == original


def test_grd_07_revoked_certificate_is_read_only_in_admin() -> None:
    cert = _cert()
    admin = _staff(Role.ADMIN)
    service.revoke(cert.pk, actor=admin, reason="Birinchi sabab")
    client = _admin_client(admin)
    assert client.get(_change_url(cert)).status_code == 200  # ko'rish mumkin
    client.post(_change_url(cert), {"revoke_reason": "Boshqa sabab"})
    cert.refresh_from_db()
    assert cert.revoke_reason == "Birinchi sabab"
    assert AuditLog.objects.filter(action=Action.CERTIFICATE_REVOKED).count() == 1


def test_grd_07_super_admin_also_revokes() -> None:
    """Egasining 2026-12-08 qarori: super admin ham bekor qiladi (audit — o'zi nomidan)."""
    cert = _cert()
    boss = _staff(Role.SUPER_ADMIN)
    response = _admin_client(boss).post(
        _change_url(cert), {"revoke_reason": "Hujjat xato berilgan"}
    )
    assert response.status_code == 302
    cert.refresh_from_db()
    assert cert.revoked_at is not None
    assert AuditLog.objects.filter(action=Action.CERTIFICATE_REVOKED, actor=boss).count() == 1


@pytest.mark.parametrize("role", [Role.INSTRUCTOR, Role.STUDENT])
def test_grd_07_only_admin_roles_can_revoke(role: Role) -> None:
    cert = _cert()
    user = _staff(role) if role != Role.STUDENT else make_user(role=role)
    _admin_client(user).post(_change_url(cert), {"revoke_reason": "Begona urinish"})
    cert.refresh_from_db()
    assert cert.revoked_at is None
    assert not AuditLog.objects.filter(action=Action.CERTIFICATE_REVOKED).exists()


def test_grd_07_admin_cannot_add_or_delete_certificates() -> None:
    cert = _cert()
    client = _admin_client(_staff(Role.ADMIN))
    assert client.get("/admin/certificates/certificate/add/").status_code == 403
    client.post(f"/admin/certificates/certificate/{cert.pk}/delete/", {"post": "yes"})
    assert Certificate.objects.filter(pk=cert.pk).exists()


def test_grd_07_revoke_reason_length_is_limited() -> None:
    cert = _cert()
    with pytest.raises(ValueError, match="sabab"):
        service.revoke(cert.pk, actor=_staff(Role.ADMIN), reason="x" * 501)
    assert Certificate.objects.get(pk=cert.pk).revoked_at is None


def test_grd_06_openapi_contract_and_no_auth() -> None:
    from tests.test_nfr_08_openapi_contract import _check
    from tests.test_nfr_08_openapi_contract import openapi as openapi_fixture

    schema = openapi_fixture.__wrapped__()  # type: ignore[attr-defined]
    cert = _cert()
    _check(
        schema, "/api/certificates/verify/{token}", APIClient().get(_verify_url(cert.token)).json()
    )
    service.revoke(cert.pk, actor=_staff(Role.ADMIN), reason="Sabab")
    _check(
        schema, "/api/certificates/verify/{token}", APIClient().get(_verify_url(cert.token)).json()
    )
    operation = schema["paths"]["/api/certificates/verify/{token}"]["get"]
    assert operation.get("security") in (None, [], [{}])  # autentifikatsiya talab qilinmaydi
