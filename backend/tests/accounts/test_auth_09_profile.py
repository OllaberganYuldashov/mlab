"""AUTH-09 (#365): profil — rasm, bio, email, telefon (ixtiyoriy), ko'rish ruxsatlari va audit."""

from __future__ import annotations

import io
from collections.abc import Iterator
from typing import Any

import pytest
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DataError, IntegrityError, transaction
from PIL import Image
from rest_framework.test import APIClient

from apps.accounts.models import Profile, ProfilePhoto, Role, User
from apps.accounts.profiles import PROFILE_PHOTO_MAX_DIM
from apps.audit.models import Action, AuditLog
from apps.sections.models import MembershipStatus, Section
from tests.accounts.factories import make_user
from tests.sections.factories import decide_membership, make_membership, make_section

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _client(user: User | None) -> APIClient:
    client = APIClient()
    if user is not None:
        client.force_authenticate(user)
    return client


def _jpeg_with_exif(size: tuple[int, int] = (40, 30)) -> bytes:
    img = Image.new("RGB", size, color=(200, 40, 40))
    exif = Image.Exif()
    exif[0x010F] = "SecretCameraMaker"  # Make
    exif[0x0132] = "2026:12:08 10:00:00"  # DateTime
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif.tobytes())
    return buf.getvalue()


def _png(size: tuple[int, int] = (24, 24)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=(10, 120, 210)).save(buf, format="PNG")
    return buf.getvalue()


def _upload(user: User, raw: bytes, name: str = "me.jpg", ctype: str = "image/jpeg") -> Any:
    return _client(user).put(
        "/api/me/profile/photo",
        {"photo": SimpleUploadedFile(name, raw, content_type=ctype)},
        format="multipart",
    )


def _member(section: Section | None = None) -> User:
    m = make_membership(section=section or make_section(), student=make_user())
    decide_membership(m, MembershipStatus.APPROVED)
    return m.student


# --- O'z profili ---


def test_auth_09_profile_empty_by_default_and_requires_login() -> None:
    student = make_user()
    assert _client(None).get("/api/me/profile").status_code in (401, 403)
    res = _client(student).get("/api/me/profile")
    assert res.status_code == 200
    assert res.json() == {"bio": "", "email": "", "phone": "", "photo_url": None}
    # GET profil yozuvini yaratmaydi
    assert not Profile.objects.filter(user=student).exists()


def test_auth_09_profile_update_normalizes_and_audits_contacts() -> None:
    student = make_user()
    res = _client(student).patch(
        "/api/me/profile",
        {
            "bio": "  ML ga qiziqaman  ",
            "email": " Talaba@Example.COM ",
            "phone": "+998 90 123-45-67",
        },
        format="json",
    )
    assert res.status_code == 200, res.json()
    assert res.json() == {
        "bio": "ML ga qiziqaman",
        "email": "Talaba@example.com",
        "phone": "+998901234567",
        "photo_url": None,
    }
    logs = AuditLog.objects.filter(action=Action.PROFILE_CONTACT_CHANGED)
    assert logs.count() == 1
    log = logs.get()
    assert log.actor_id == student.pk
    assert log.target_id == str(student.pk)
    assert log.after == {"fields": ["email", "phone"]}
    # Audit jurnaliga email/telefon qiymatlari tushmaydi (shaxsiy ma'lumotni ko'paytirmaslik)
    assert "example.com" not in str(log.before) + str(log.after)
    assert "901234567" not in str(log.before) + str(log.after)

    # Faqat bio o'zgarsa — audit yo'q; bir xil qiymat qayta yuborilsa ham yo'q
    _client(student).patch(
        "/api/me/profile", {"bio": "Yangi", "email": "Talaba@EXAMPLE.com"}, format="json"
    )
    assert logs.count() == 1
    _client(student).patch("/api/me/profile", {"phone": ""}, format="json")
    assert logs.count() == 2
    assert logs.order_by("-id").first().after == {"fields": ["phone"]}  # type: ignore[union-attr]


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"bio": "x" * 301}, "bio"),
        ({"email": "not-an-email"}, "email"),
        ({"email": "a@" + "b" * 250 + ".uz"}, "email"),
        ({"phone": "+7 999 123 45 67"}, "phone"),
        ({"phone": "+99890123456"}, "phone"),
        ({"phone": "90 123 45 67"}, "phone"),
        ({"bio": "a\x00b"}, "bio"),
    ],
)
def test_auth_09_profile_validation(payload: dict[str, str], field: str) -> None:
    student = make_user()
    res = _client(student).patch("/api/me/profile", payload, format="json")
    assert res.status_code == 400
    assert field in res.json()


def test_auth_09_profile_rejects_unknown_and_readonly_fields() -> None:
    student = make_user()
    res = _client(student).patch(
        "/api/me/profile", {"role": Role.ADMIN, "full_name": "X", "bio": "ok"}, format="json"
    )
    # Mass assignment: noma'lum maydonlar e'tiborsiz, rol va FIO o'zgarmaydi
    assert res.status_code == 200
    student.refresh_from_db()
    assert student.role == Role.STUDENT
    assert student.full_name != "X"


def test_auth_09_profile_db_constraints() -> None:
    user = make_user()
    for bad in ({"phone": "12345"}, {"bio": "x" * 301}, {"email": "no-at-sign"}):
        with pytest.raises((IntegrityError, DataError)), transaction.atomic():
            Profile.objects.create(user=user, **bad)


# --- Rasm ---


def test_auth_09_photo_reencoded_exif_stripped_and_resized() -> None:
    student = make_user()
    big = Image.new("RGB", (1200, 900), color=(0, 0, 0))
    buf = io.BytesIO()
    big.save(buf, format="JPEG", exif=Image.Exif().tobytes())
    res = _upload(student, _jpeg_with_exif())
    assert res.status_code == 200, res.json()
    url = res.json()["photo_url"]
    photo = ProfilePhoto.objects.get(user=student)
    assert url == f"/api/profile-photos/{photo.token}"
    assert len(photo.token) >= 32
    raw = bytes(photo.data)
    assert b"SecretCameraMaker" not in raw
    with Image.open(io.BytesIO(raw)) as img:
        assert img.format == "JPEG"
        assert not img.getexif()

    res = _upload(student, buf.getvalue())
    assert res.status_code == 200
    photo = ProfilePhoto.objects.get(user=student)
    assert max(photo.width, photo.height) == PROFILE_PHOTO_MAX_DIM
    # Yangi rasm — yangi token: eski URL ishlamaydi (taxmin qilinmaydi, keshdan ham qaytmaydi)
    assert res.json()["photo_url"] != url
    assert _client(student).get(url).status_code == 404


def test_auth_09_photo_rejects_bad_files() -> None:
    student = make_user()
    too_big = b"\x89PNG\r\n\x1a\n" + b"0" * (1024 * 1024)
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"></svg>'
    gif = io.BytesIO()
    Image.new("RGB", (4, 4)).save(gif, format="GIF")
    for raw, name, ctype in (
        (too_big, "a.png", "image/png"),
        (svg, "a.svg", "image/svg+xml"),
        (gif.getvalue(), "a.gif", "image/gif"),
        (b"not-an-image", "a.png", "image/png"),
    ):
        res = _upload(student, raw, name, ctype)
        assert res.status_code == 400, name
        assert "photo" in res.json()
    res = _client(student).put("/api/me/profile/photo", {}, format="multipart")
    assert res.status_code == 400
    assert not ProfilePhoto.objects.filter(user=student).exists()


def test_auth_09_photo_delete() -> None:
    student = make_user()
    url = _upload(student, _png(), "a.png", "image/png").json()["photo_url"]
    assert _client(student).delete("/api/me/profile/photo").status_code == 204
    assert not ProfilePhoto.objects.filter(user=student).exists()
    assert _client(student).get(url).status_code == 404
    assert _client(student).get("/api/me/profile").json()["photo_url"] is None
    # Takror o'chirish — 204 (idempotent)
    assert _client(student).delete("/api/me/profile/photo").status_code == 204


def test_auth_09_photo_visibility_idor() -> None:
    section = make_section()
    owner = _member(section)
    classmate = _member(section)
    instructor = section.instructor
    admin = make_user(role=Role.ADMIN, direction=None)
    stranger = _member()  # boshqa guruh talabasi
    other_instructor = make_section().instructor
    pending = make_membership(section=section, student=make_user()).student  # tasdiqlanmagan

    url = _upload(owner, _png(), "a.png", "image/png").json()["photo_url"]
    for viewer in (owner, classmate, instructor, admin):
        res = _client(viewer).get(url)
        assert res.status_code == 200, viewer.role
        assert res["Content-Type"] == "image/png"
        assert res["Cache-Control"] == "private, no-store"
        assert res["X-Content-Type-Options"] == "nosniff"
    for viewer in (stranger, other_instructor, pending):
        assert _client(viewer).get(url).status_code == 404, viewer.role
    assert _client(None).get(url).status_code in (401, 403)
    # Noto'g'ri token — 404
    assert _client(admin).get("/api/profile-photos/" + "A" * 43).status_code == 404

    # O'qituvchi rasmini o'z guruhi talabasi ko'radi (chatda)
    inst_url = _upload(instructor, _png(), "i.png", "image/png").json()["photo_url"]
    assert _client(owner).get(inst_url).status_code == 200
    assert _client(stranger).get(inst_url).status_code == 404


# --- Boshqa foydalanuvchining profili ---


def test_auth_09_user_profile_visible_to_self_instructor_admin_only() -> None:
    section = make_section()
    owner = _member(section)
    classmate = _member(section)
    instructor = section.instructor
    admin = make_user(role=Role.ADMIN, direction=None)
    super_admin = make_user(role=Role.SUPER_ADMIN, direction=None, is_superuser=True)
    other_instructor = make_section().instructor
    stranger = _member()

    _client(owner).patch(
        "/api/me/profile",
        {"bio": "Salom", "email": "o@example.com", "phone": "+998901112233"},
        format="json",
    )
    path = f"/api/users/{owner.pk}/profile"
    for viewer in (owner, instructor, admin, super_admin):
        res = _client(viewer).get(path)
        assert res.status_code == 200, viewer.role
        assert res.json() == {
            "id": owner.pk,
            "full_name": owner.full_name,
            "role": Role.STUDENT,
            "bio": "Salom",
            "email": "o@example.com",
            "phone": "+998901112233",
            "photo_url": None,
        }
    # Kursdosh ham email/telefonni ko'rmaydi (faqat ism va rasm — chatda)
    for viewer in (classmate, other_instructor, stranger):
        assert _client(viewer).get(path).status_code == 404, viewer.role
    assert _client(None).get(path).status_code in (401, 403)
    assert _client(admin).get("/api/users/999999999/profile").status_code == 404

    # O'qituvchi chiqarilgan talabani endi ko'rmaydi
    membership = owner.memberships.get(section=section)
    decide_membership(membership, MembershipStatus.REMOVED)
    assert _client(instructor).get(path).status_code == 404


def test_auth_09_me_and_chat_expose_photo_url() -> None:
    section = make_section()
    owner = _member(section)
    classmate = _member(section)
    url = _upload(owner, _png(), "a.png", "image/png").json()["photo_url"]
    assert _client(owner).get("/api/auth/me").json()["photo_url"] == url
    assert _client(classmate).get("/api/auth/me").json()["photo_url"] is None

    assert _client(owner).post("/api/me/chat", {"text": "salom"}, format="json").status_code == 201
    _client(classmate).post("/api/me/chat", {"text": "hey"}, format="json")
    msgs = _client(classmate).get("/api/me/chat").json()["messages"]
    by_author = {m["author"]["id"]: m["author"] for m in msgs}
    assert by_author[owner.pk]["photo_url"] == url
    assert by_author[classmate.pk]["photo_url"] is None
    # Chat muallifida faqat ism va rasm (email/telefon yo'q)
    assert set(by_author[owner.pk]) == {"id", "full_name", "role", "photo_url"}


def test_auth_09_profile_writes_are_throttled(settings: object) -> None:
    settings.PROFILE_UPDATE_RATE = "2/min"  # type: ignore[attr-defined]
    student = make_user()
    client = _client(student)
    for _ in range(2):
        assert client.patch("/api/me/profile", {"bio": "a"}, format="json").status_code == 200
    assert client.patch("/api/me/profile", {"bio": "b"}, format="json").status_code == 429
    # O'qish cheklanmaydi
    assert client.get("/api/me/profile").status_code == 200
