"""MON-05 (I4-07): o'qituvchi plitkadan talabaga shaxsiy xabar yoki maslahat yuboradi."""

from __future__ import annotations

from typing import Any
from unittest import mock

import pytest
from django.core.cache import cache
from django.utils import timezone

from apps.monitoring.models import MESSAGE_MAX_LENGTH, InstructorMessage
from apps.sections.models import Membership, MembershipStatus
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_instructor, make_membership

pytestmark = pytest.mark.django_db

STUDENT_URL = "/api/labs/M01/messages"


@pytest.fixture(autouse=True)
def _clean_cache() -> Any:
    cache.clear()
    yield
    cache.clear()


def _url(membership: Membership) -> str:
    return f"/api/sections/{membership.section_id}/monitoring/messages"


def _send(
    client: Any, membership: Membership, text: str = "Qadam 2: X ni normallashtiring.", **extra: Any
) -> Any:
    body = {"student": membership.student_id, "topic": "M01", "text": text, **extra}
    return client.post(_url(membership), body, format="json")


def test_mon_05_instructor_sends_student_sees_it() -> None:
    membership = _approved()
    response = _send(_client(membership.section.instructor), membership)
    assert response.status_code == 201
    assert response.json()["text"] == "Qadam 2: X ni normallashtiring."
    messages = _client(membership.student).get(STUDENT_URL).json()["messages"]
    assert [m["text"] for m in messages] == ["Qadam 2: X ni normallashtiring."]
    assert messages[0]["sender"] == membership.section.instructor.full_name
    assert messages[0]["created_at"]


def test_mon_05_messages_newest_first_and_only_own() -> None:
    membership = _approved()
    other = make_membership(section=membership.section, student=make_user())
    other.status = MembershipStatus.APPROVED
    other.decided_at = timezone.now()
    other.decided_by = membership.section.instructor
    other.save()
    instructor = _client(membership.section.instructor)
    _send(instructor, membership, "birinchi")
    _send(instructor, membership, "ikkinchi")
    _send(instructor, other, "boshqaga")
    texts = [m["text"] for m in _client(membership.student).get(STUDENT_URL).json()["messages"]]
    assert texts == ["ikkinchi", "birinchi"]


def test_mon_05_text_is_trimmed_and_limited() -> None:
    membership = _approved()
    instructor = _client(membership.section.instructor)
    assert _send(instructor, membership, "   ").status_code == 400
    assert _send(instructor, membership, "x" * (MESSAGE_MAX_LENGTH + 1)).status_code == 400
    assert _send(instructor, membership, "x" * MESSAGE_MAX_LENGTH).status_code == 201


def test_mon_05_html_is_stored_as_plain_text() -> None:
    membership = _approved()
    _send(_client(membership.section.instructor), membership, "<script>alert(1)</script>")
    assert InstructorMessage.objects.get().text == "<script>alert(1)</script>"


def test_mon_05_foreign_instructor_cannot_message_idor() -> None:
    membership = _approved()
    response = _send(_client(make_instructor()), membership)
    assert response.status_code == 404
    assert InstructorMessage.objects.count() == 0


def test_mon_05_student_of_other_section_is_404() -> None:
    membership = _approved()
    outsider = _approved()
    body = {"student": outsider.student_id, "topic": "M01", "text": "salom"}
    response = _client(membership.section.instructor).post(_url(membership), body, format="json")
    assert response.status_code == 404
    assert _send(_client(membership.section.instructor), membership, topic="M99").status_code == 404


def test_mon_05_student_cannot_send_and_non_member_cannot_read() -> None:
    membership = _approved()
    assert _send(_client(membership.student), membership).status_code == 403
    assert _client(make_user()).get(STUDENT_URL).status_code == 403
    assert _client(membership.section.instructor).get(STUDENT_URL).status_code == 403


def test_mon_05_message_pushed_to_student_channel() -> None:
    membership = _approved()
    with mock.patch("apps.monitoring.views_messages.user_event") as push:
        _send(_client(membership.section.instructor), membership, "real vaqt")
    push.assert_called_once()
    user_id, event = push.call_args.args
    assert user_id == membership.student_id
    assert event["type"] == "monitor.message"
    assert event["topic"] == "M01"
    assert event["message"]["text"] == "real vaqt"
