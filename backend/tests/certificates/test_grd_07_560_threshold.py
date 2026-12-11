"""GRD-05, GRD-07 (#560): baho < 90 bo'lsa ogohlantirish; bekor qilingandan keyin qayta berish.

- Sertifikat avtomatik bekor qilinmaydi (bekor qilish — faqat admin, sabab va audit bilan).
- O'qituvchi `PUT .../score` javobida va jurnal qatorida `certificate_warning: "below_threshold"`
  belgisini ko'radi va admin'ga murojaat qiladi.
- Bekor qilingan sertifikatdan keyin ≥ 90 qayta tasdiqlansa — yangi raqamli sertifikat; eski QR
  havolasi "bekor qilingan" bo'lib qoladi. Bir vaqtda faqat bitta faol sertifikat (qisman unikal).
"""

from __future__ import annotations

from collections.abc import Iterator
from decimal import Decimal
from typing import Any

import pytest
from django.core.cache import cache
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import Client
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.certificates import service
from apps.certificates.models import Certificate
from apps.sections.models import Membership
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client

pytestmark = pytest.mark.django_db

BELOW = "below_threshold"


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _score_url(lab: Membership) -> str:
    return f"/api/sections/{lab.section_id}/students/{lab.student_id}/score"


def _confirm(lab: Membership, score: str) -> dict[str, Any]:
    res = _client(lab.section.instructor).put(
        _score_url(lab), {"score": score, "reason": "Yakuniy suhbat natijasi"}, format="json"
    )
    assert res.status_code == 200, res.content
    body: dict[str, Any] = res.json()
    return body


def _gradebook_row(lab: Membership) -> dict[str, Any]:
    res = _client(lab.section.instructor).get(f"/api/sections/{lab.section_id}/gradebook")
    assert res.status_code == 200
    (row,) = [r for r in res.json()["results"] if r["student"]["id"] == lab.student_id]
    return dict(row)


def _admin() -> User:
    return make_user(role=Role.ADMIN, direction=None)


def test_grd_07_560_lowered_score_warns_but_does_not_revoke() -> None:
    lab = _approved()
    first = _confirm(lab, "95.00")
    assert first["certificate_warning"] is None
    assert _gradebook_row(lab)["certificate_warning"] is None

    body = _confirm(lab, "70.00")
    assert body["certificate_warning"] == BELOW
    assert body["confirmed"]["score"] == "70.00"
    cert = Certificate.objects.get(student=lab.student)
    assert cert.revoked_at is None  # avtomatik bekor qilinmaydi
    assert cert.score == Decimal("95.00")  # hujjatdagi ball berilgan paytdagicha
    assert _gradebook_row(lab)["certificate_warning"] == BELOW
    # GET ham shu belgini ko'rsatadi (o'qituvchi sahifani qayta ochsa).
    got = _client(lab.section.instructor).get(_score_url(lab)).json()
    assert got["certificate_warning"] == BELOW

    # Ball yana ≥ 90 bo'lsa — ogohlantirish yo'qoladi, sertifikat o'sha.
    assert _confirm(lab, "92.00")["certificate_warning"] is None
    assert Certificate.objects.get().pk == cert.pk


def test_grd_07_560_revoked_certificate_has_no_warning() -> None:
    lab = _approved()
    _confirm(lab, "95.00")
    service.revoke(Certificate.objects.get().pk, actor=_admin(), reason="Halollik buzilishi")
    assert _confirm(lab, "70.00")["certificate_warning"] is None
    assert _gradebook_row(lab)["certificate_warning"] is None


def test_grd_07_560_no_certificate_no_warning() -> None:
    lab = _approved()
    assert _confirm(lab, "60.00")["certificate_warning"] is None
    assert _gradebook_row(lab)["certificate_warning"] is None


def test_grd_07_560_reissue_after_revoke_gets_new_number() -> None:
    lab = _approved()
    _confirm(lab, "95.00")
    old = Certificate.objects.get()
    service.revoke(old.pk, actor=_admin(), reason="Baho qayta ko'rib chiqildi")
    _confirm(lab, "70.00")
    assert Certificate.objects.count() == 1  # < 90 — yangi sertifikat yo'q

    _confirm(lab, "93.00")
    new = Certificate.objects.get(revoked_at__isnull=True)
    assert new.pk != old.pk
    assert new.number != old.number
    assert new.token != old.token
    assert new.score == Decimal("93.00")
    # Qayta tasdiqlash idempotent — uchinchi sertifikat yo'q.
    _confirm(lab, "94.00")
    assert Certificate.objects.count() == 2

    anon = APIClient()
    assert anon.get(f"/api/certificates/verify/{old.token}").json()["status"] == "revoked"
    assert anon.get(f"/api/certificates/verify/{new.token}").json()["status"] == "valid"
    # Talaba ikkalasini ko'radi, PDF faqat faolida.
    student = _client(lab.student)
    numbers = {c["number"] for c in student.get("/api/me/certificates").json()}
    assert numbers == {old.number, new.number}
    assert student.get(f"/api/me/certificates/{new.number}.pdf").status_code == 200
    assert student.get(f"/api/me/certificates/{old.number}.pdf").status_code == 404


def test_grd_07_560_only_one_active_certificate_per_course() -> None:
    lab = _approved()
    _confirm(lab, "95.00")
    cert = Certificate.objects.get()
    fields = {
        "student": cert.student,
        "course": cert.course,
        "section": cert.section,
        "score": Decimal("96.00"),
        "full_name": "x",
        "course_title": "x",
        "instructor_name": "x",
    }
    with pytest.raises(IntegrityError), transaction.atomic():
        Certificate.objects.create(number="MLAB-2026-ZZZZZZZZ", token="t" * 22, **fields)
    service.revoke(cert.pk, actor=_admin(), reason="Sabab")
    Certificate.objects.create(number="MLAB-2026-YYYYYYYY", token="u" * 22, **fields)
    assert Certificate.objects.filter(student=lab.student).count() == 2


def test_grd_07_560_admin_filter_below_threshold() -> None:
    low, high = _approved(), _approved()
    _confirm(low, "95.00")
    _confirm(low, "70.00")
    _confirm(high, "96.00")
    client = Client()
    client.force_login(_admin())
    res = client.get("/admin/certificates/certificate/?current_score=below")
    assert res.status_code == 200
    page = res.content.decode()
    low_cert = Certificate.objects.get(student=low.student)
    high_cert = Certificate.objects.get(student=high.student)
    assert low_cert.number in page
    assert high_cert.number not in page
    everything = client.get("/admin/certificates/certificate/").content.decode()
    assert low_cert.number in everything
    assert high_cert.number in everything


def test_grd_07_560_openapi_contract() -> None:
    from tests.test_nfr_08_openapi_contract import _check
    from tests.test_nfr_08_openapi_contract import openapi as openapi_fixture

    schema = openapi_fixture.__wrapped__()  # type: ignore[attr-defined]
    lab = _approved()
    _confirm(lab, "95.00")
    body = _confirm(lab, "70.00")
    template = "/api/sections/{section_id}/students/{student_id}/score"
    _check(schema, template, body, method="put")
    instructor = _client(lab.section.instructor)
    _check(schema, template, instructor.get(_score_url(lab)).json())
    book = instructor.get(f"/api/sections/{lab.section_id}/gradebook").json()
    _check(schema, "/api/sections/{section_id}/gradebook", book)
    assert book["results"][0]["certificate_warning"] == BELOW


def _migrate_to_latest() -> None:
    """Boshqa migratsiya testlari ilovalarni oraliq holatda qoldirishi mumkin."""
    executor = MigrationExecutor(connection)
    executor.migrate(executor.loader.graph.leaf_nodes())


@pytest.mark.django_db(transaction=True)
def test_grd_07_560_migration_0002_reversible() -> None:
    _migrate_to_latest()
    executor = MigrationExecutor(connection)
    executor.migrate([("certificates", "0001_initial")])
    executor.loader.build_graph()
    executor.migrate([("certificates", "0002_active_certificate_unique")])
    _migrate_to_latest()


@pytest.mark.django_db(transaction=True)
def test_grd_07_560_migration_reverse_refuses_with_reissued_certificates() -> None:
    _migrate_to_latest()
    lab = _approved()
    _confirm(lab, "95.00")
    service.revoke(Certificate.objects.get().pk, actor=_admin(), reason="Sabab")
    _confirm(lab, "96.00")
    assert Certificate.objects.count() == 2
    executor = MigrationExecutor(connection)
    with pytest.raises(RuntimeError, match="qayta berilgan"):
        executor.migrate([("certificates", "0001_initial")])
    assert Certificate.objects.count() == 2  # hech narsa o'chirilmadi
