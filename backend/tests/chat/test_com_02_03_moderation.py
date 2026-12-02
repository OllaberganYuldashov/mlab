"""COM-02 (I4-10): chat moderatsiyasi; COM-03 (I4-11): o'qituvchidan guruhga e'lonlar.

O'chirish yumshoq ("o'chirildi" ko'rinadi), audit jurnalida; chatni yopish/ochish — guruh sozlamasi
(SET-05), u ham auditda. E'lonlar — faqat o'z guruhi (begona — 404), talaba faqat o'qiydi.
"""

from __future__ import annotations

from typing import Any

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import Action, AuditLog
from apps.chat.models import ANNOUNCEMENT_MAX_LENGTH, Announcement, ChatMessage
from apps.chat.views import ANNOUNCEMENTS_LIMIT
from apps.sections.models import Membership, MembershipStatus, Section
from tests.accounts.factories import make_user
from tests.sections.factories import make_instructor, make_membership, make_section

pytestmark = pytest.mark.django_db


def _member(section: Section | None = None) -> Membership:
    membership = make_membership(section=section or make_section(), student=make_user())
    membership.status = MembershipStatus.APPROVED
    membership.decided_at = timezone.now()
    membership.decided_by = membership.section.instructor
    membership.save()
    return membership


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def _say(section: Section, author: User, text: str = "Salom") -> ChatMessage:
    return ChatMessage.objects.create(section=section, author=author, text=text)


def _delete_url(message: ChatMessage, section: Section | None = None) -> str:
    return f"/api/sections/{(section or message.section).pk}/chat/{message.pk}"


# --- COM-02: xabarni o'chirish ---


def test_com_02_instructor_soft_deletes_message_and_it_is_audited() -> None:
    membership = _member()
    section = membership.section
    message = _say(section, membership.student, "Yomon so'z")
    instructor = _client(section.instructor)

    response = instructor.delete(_delete_url(message))
    assert response.status_code == 204
    message.refresh_from_db()
    assert message.deleted_at is not None
    assert ChatMessage.objects.filter(pk=message.pk).exists()  # yumshoq

    history = _client(membership.student).get("/api/me/chat").json()["messages"]
    assert history[0] == {**history[0], "id": message.pk, "deleted": True, "text": ""}
    log = AuditLog.objects.get(action=Action.CHAT_MESSAGE_DELETED)
    assert log.actor == section.instructor
    assert log.target_id == str(message.pk)
    assert log.before == {"author_id": membership.student.pk, "section_id": section.pk}

    # Takror o'chirish — natija o'sha, audit yozuvi ikkinchi marta yozilmaydi (idempotent).
    assert instructor.delete(_delete_url(message)).status_code == 204
    assert AuditLog.objects.filter(action=Action.CHAT_MESSAGE_DELETED).count() == 1


def test_com_02_admin_can_delete() -> None:
    membership = _member()
    message = _say(membership.section, membership.student)
    admin = make_user(role=Role.ADMIN)
    assert _client(admin).delete(_delete_url(message)).status_code == 204


def test_com_02_students_and_strangers_cannot_delete() -> None:
    membership = _member()
    section = membership.section
    other_member = _member(section)
    message = _say(section, other_member.student)
    stranger_section = make_section()
    stranger_message = _say(stranger_section, stranger_section.instructor)

    # Talaba (hatto o'z guruhidagi boshqa xabarni) o'chira olmaydi.
    assert _client(membership.student).delete(_delete_url(message)).status_code == 403
    # Begona o'qituvchi — 404 (guruh mavjudligi oshkor qilinmaydi).
    assert _client(make_instructor()).delete(_delete_url(message)).status_code == 404
    # O'z guruhi URL'i orqali boshqa guruh xabari — 404 (IDOR).
    url = _delete_url(stranger_message, section=section)
    assert _client(section.instructor).delete(url).status_code == 404
    assert not ChatMessage.objects.filter(deleted_at__isnull=False).exists()
    assert (
        _client(section.instructor).delete(f"/api/sections/{section.pk}/chat/999999").status_code
        == 404
    )


def test_com_02_delete_is_published_realtime(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[tuple[int, dict[str, Any]]] = []
    monkeypatch.setattr("apps.chat.realtime.publish", lambda sid, body: sent.append((sid, body)))
    membership = _member()
    message = _say(membership.section, membership.student)
    _client(membership.section.instructor).delete(_delete_url(message))
    assert sent == [(membership.section.pk, {**sent[0][1], "id": message.pk, "deleted": True})]
    assert sent[0][1]["text"] == ""


def test_com_02_closing_chat_is_audited_and_published(monkeypatch: pytest.MonkeyPatch) -> None:
    states: list[tuple[int, bool]] = []
    monkeypatch.setattr(
        "apps.chat.realtime.publish_state", lambda sid, enabled: states.append((sid, enabled))
    )
    membership = _member()
    section = membership.section
    instructor = _client(section.instructor)
    url = f"/api/sections/{section.pk}/settings"

    assert instructor.patch(url, {"chat_enabled": False}, format="json").status_code == 200
    blocked = _client(membership.student).post("/api/me/chat", {"text": "x"}, format="json")
    assert blocked.status_code == 403
    assert AuditLog.objects.filter(action=Action.SECTION_SETTINGS_CHANGED).count() == 1
    # Boshqa sozlama o'zgarishi chat holatini e'lon qilmaydi.
    instructor.patch(url, {"late_hours": 3}, format="json")
    instructor.patch(url, {"chat_enabled": None}, format="json")  # kurs qiymati (ochiq)
    assert states == [(section.pk, False), (section.pk, True)]


# --- COM-03: e'lonlar ---


def _ann_url(section: Section) -> str:
    return f"/api/sections/{section.pk}/announcements"


def test_com_03_instructor_crud_and_student_sees_own_section(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    changed: list[int] = []
    monkeypatch.setattr("apps.chat.realtime.announcements_changed", changed.append)
    membership = _member()
    section = membership.section
    instructor = _client(section.instructor)
    student = _client(membership.student)

    created = instructor.post(_ann_url(section), {"text": "  Ertaga test  "}, format="json")
    assert created.status_code == 201
    body = created.json()
    assert body["text"] == "Ertaga test"
    assert body["author"] == section.instructor.full_name
    item = f"{_ann_url(section)}/{body['id']}"

    edited = instructor.patch(item, {"text": "Test payshanba kuni"}, format="json")
    assert edited.status_code == 200
    assert edited.json()["text"] == "Test payshanba kuni"
    assert edited.json()["updated_at"] >= body["updated_at"]

    for client, url in ((student, "/api/me/announcements"), (instructor, _ann_url(section))):
        got = client.get(url)
        assert got.status_code == 200
        assert [a["text"] for a in got.json()["announcements"]] == ["Test payshanba kuni"]

    assert instructor.delete(item).status_code == 204
    assert not Announcement.objects.exists()
    assert student.get("/api/me/announcements").json()["announcements"] == []
    assert changed == [section.pk] * 3


def test_com_03_newest_first_and_bounded() -> None:
    section = make_section()
    for i in range(ANNOUNCEMENTS_LIMIT + 2):
        Announcement.objects.create(section=section, author=section.instructor, text=f"E{i}")
    got = _client(section.instructor).get(_ann_url(section)).json()["announcements"]
    assert len(got) == ANNOUNCEMENTS_LIMIT
    assert got[0]["text"] == f"E{ANNOUNCEMENTS_LIMIT + 1}"


def test_com_03_validation() -> None:
    section = make_section()
    instructor = _client(section.instructor)
    for text in ("", "   ", "x" * (ANNOUNCEMENT_MAX_LENGTH + 1)):
        assert instructor.post(_ann_url(section), {"text": text}, format="json").status_code == 400


def test_com_03_permissions_idor() -> None:
    membership = _member()
    section = membership.section
    announcement = Announcement.objects.create(
        section=section, author=section.instructor, text="Ichki"
    )
    item = f"{_ann_url(section)}/{announcement.pk}"
    student = _client(membership.student)
    stranger = _client(make_instructor())
    other_section = make_section()

    # Talaba yozolmaydi va o'qituvchi API'sini ko'rmaydi.
    assert student.post(_ann_url(section), {"text": "x"}, format="json").status_code == 403
    assert student.get(_ann_url(section)).status_code == 403
    assert student.delete(item).status_code == 403
    # Begona o'qituvchi — 404 (ko'rish, yaratish, tahrirlash, o'chirish).
    assert stranger.get(_ann_url(section)).status_code == 404
    assert stranger.post(_ann_url(section), {"text": "x"}, format="json").status_code == 404
    assert stranger.patch(item, {"text": "x"}, format="json").status_code == 404
    assert stranger.delete(item).status_code == 404
    # Boshqa guruh URL'i orqali — 404.
    owner = _client(other_section.instructor)
    cross = f"{_ann_url(other_section)}/{announcement.pk}"
    assert owner.patch(cross, {"text": "x"}, format="json").status_code == 404
    assert owner.delete(cross).status_code == 404
    announcement.refresh_from_db()
    assert announcement.text == "Ichki"
    # Boshqa guruh talabasi bu e'lonni ko'rmaydi.
    outsider = _member(other_section)
    assert _client(outsider.student).get("/api/me/announcements").json()["announcements"] == []


def test_com_03_student_without_section_is_forbidden() -> None:
    assert _client(make_user()).get("/api/me/announcements").status_code == 403
