"""COM-01, SET-05 (I4-09): guruh chati — tarix (keyset), yozish, ruxsat va flood limiti."""

from __future__ import annotations

from typing import Any

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.chat.models import TEXT_MAX_LENGTH, ChatMessage
from apps.chat.views import PAGE_SIZE
from apps.sections.models import Membership, MembershipStatus, Section
from tests.accounts.factories import make_user
from tests.sections.factories import make_instructor, make_membership, make_section

pytestmark = pytest.mark.django_db

ME_URL = "/api/me/chat"


@pytest.fixture(autouse=True)
def _clean_cache() -> Any:
    cache.clear()
    yield
    cache.clear()


def _member(section: Section | None = None, status: str = MembershipStatus.APPROVED) -> Membership:
    membership = make_membership(section=section or make_section(), student=make_user())
    if status != MembershipStatus.PENDING:
        membership.status = status
        membership.decided_at = timezone.now()
        membership.decided_by = membership.section.instructor
        membership.save()
    return membership


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def _staff_url(section: Section) -> str:
    return f"/api/sections/{section.pk}/chat"


def test_com_01_student_and_instructor_talk_in_one_section() -> None:
    membership = _member()
    section = membership.section
    student, instructor = _client(membership.student), _client(section.instructor)
    response = student.post(ME_URL, {"text": "Salom, ustoz!"}, format="json")
    assert response.status_code == 201
    assert response.json()["author"]["full_name"] == membership.student.full_name
    assert instructor.post(_staff_url(section), {"text": "Salom"}, format="json").status_code == 201
    for client, url in ((student, ME_URL), (instructor, _staff_url(section))):
        body = client.get(url).json()
        assert [m["text"] for m in body["messages"]] == ["Salom", "Salom, ustoz!"]
        assert body["messages"][0]["author"]["role"] == Role.INSTRUCTOR
        assert body["chat_enabled"] is True


def test_com_01_history_uses_keyset_pagination() -> None:
    membership = _member()
    author = membership.student
    for i in range(PAGE_SIZE + 5):
        ChatMessage.objects.create(section=membership.section, author=author, text=f"m{i}")
    client = _client(author)
    first = client.get(ME_URL).json()
    assert len(first["messages"]) == PAGE_SIZE
    assert first["messages"][0]["text"] == f"m{PAGE_SIZE + 4}"
    second = client.get(f"{ME_URL}?before={first['next_before']}").json()
    assert [m["text"] for m in second["messages"]] == [f"m{i}" for i in range(4, -1, -1)]
    assert second["next_before"] is None
    assert client.get(f"{ME_URL}?before=abc").status_code == 400
    # #421: ASCII bo'lmagan raqam (²) va bigint chegarasidan katta son -> 400 (500 emas).
    for bad in ("²", "0", "-1", "99999999999999999999999"):
        assert client.get(f"{ME_URL}?before={bad}").status_code == 400
    staff = _client(membership.section.instructor)
    for bad in ("²", "99999999999999999999999"):
        assert staff.get(f"{_staff_url(membership.section)}?before={bad}").status_code == 400


def test_com_01_deleted_message_text_hidden() -> None:
    membership = _member()
    ChatMessage.objects.create(
        section=membership.section, author=membership.student, text="sir", deleted_at=timezone.now()
    )
    [message] = _client(membership.student).get(ME_URL).json()["messages"]
    assert message["deleted"] is True
    assert message["text"] == ""


def test_com_01_text_limits_and_html_kept_as_text() -> None:
    client = _client(_member().student)
    assert client.post(ME_URL, {"text": "  "}, format="json").status_code == 400
    too_long = {"text": "x" * (TEXT_MAX_LENGTH + 1)}
    assert client.post(ME_URL, too_long, format="json").status_code == 400
    response = client.post(ME_URL, {"text": "<img src=x onerror=alert(1)>"}, format="json")
    assert response.json()["text"] == "<img src=x onerror=alert(1)>"


def test_set_05_chat_disabled_blocks_students_not_instructor() -> None:
    membership = _member()
    section = membership.section
    section.chat_enabled = False
    section.save(update_fields=["chat_enabled"])
    response = _client(membership.student).post(ME_URL, {"text": "hi"}, format="json")
    assert response.status_code == 403
    assert response.json()["code"] == "chat_disabled"
    assert _client(membership.student).get(ME_URL).json()["chat_enabled"] is False
    instructor = _client(section.instructor)
    assert instructor.post(_staff_url(section), {"text": "ok"}, format="json").status_code == 201


def test_com_01_student_flood_is_throttled() -> None:
    client = _client(_member().student)
    codes = [client.post(ME_URL, {"text": f"{i}"}, format="json").status_code for i in range(12)]
    assert codes.count(201) == 10
    assert codes[-1] == 429


def test_com_01_outsiders_cannot_read_or_write_idor() -> None:
    membership = _member()
    section = membership.section
    other = _member()
    ChatMessage.objects.create(section=section, author=membership.student, text="ichki")
    # Boshqa guruh talabasi faqat o'z guruhini ko'radi.
    assert _client(other.student).get(ME_URL).json()["messages"] == []
    # Begona o'qituvchi — 404.
    stranger = _client(make_instructor())
    assert stranger.get(_staff_url(section)).status_code == 404
    assert stranger.post(_staff_url(section), {"text": "x"}, format="json").status_code == 404
    # Talaba guruh URL'idan foydalana olmaydi.
    assert _client(membership.student).get(_staff_url(section)).status_code == 403


@pytest.mark.parametrize("status", [MembershipStatus.PENDING, MembershipStatus.REMOVED])
def test_com_01_not_approved_student_has_no_chat(status: str) -> None:
    client = _client(_member(status=status).student)
    assert client.get(ME_URL).status_code == 403
    assert client.post(ME_URL, {"text": "x"}, format="json").status_code == 403


def test_com_01_admin_sees_any_section() -> None:
    membership = _member()
    admin = _client(make_user(role=Role.ADMIN, direction=None))
    assert admin.get(_staff_url(membership.section)).status_code == 200
