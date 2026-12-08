"""MON-06, COM-01 (#492): o'qituvchi huquqi o'zgarganda monitoring va chat WS darhol yopiladi.

Avval faqat `is_active=False` va parol o'zgarishi yopardi; rol o'zgarishi yoki guruh boshqa
o'qituvchiga berilishi ulanishni `MAX_LIFETIME_SECONDS` (15 daqiqa) gacha ochiq qoldirardi.
Xodim ulanishlari ham `user-<id>` kanaliga qo'shiladi — `force.close` shu kanalga yuboriladi.
"""

from __future__ import annotations

from typing import Any

import pytest

from apps.accounts.models import Role
from apps.sections import realtime
from tests.sections.factories import make_instructor, make_section

pytestmark = pytest.mark.django_db

Sent = list[tuple[str, dict[str, Any]]]


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> Sent:
    calls: Sent = []
    monkeypatch.setattr(
        realtime, "_safe_send", lambda group, message: calls.append((group, message))
    )
    return calls


def _closed(sent: Sent, user_id: int) -> bool:
    return (realtime.user_group(user_id), {"type": "force.close"}) in sent


def test_mon_06_instructor_deactivated_sockets_closed(
    sent: Sent, django_capture_on_commit_callbacks: Any
) -> None:
    instructor = make_instructor()
    with django_capture_on_commit_callbacks(execute=True):
        instructor.is_active = False
        instructor.save(update_fields=["is_active"])
    assert _closed(sent, instructor.pk)


def test_mon_06_role_change_closes_sockets(
    sent: Sent, django_capture_on_commit_callbacks: Any
) -> None:
    instructor = make_instructor()
    with django_capture_on_commit_callbacks(execute=True):
        instructor.role = Role.ADMIN
        instructor.student_limit = None  # limit faqat o'qituvchida (CHECK)
        instructor.save(update_fields=["role", "student_limit"])
    assert _closed(sent, instructor.pk)


def test_mon_06_section_reassigned_closes_old_instructor_sockets(
    sent: Sent, django_capture_on_commit_callbacks: Any
) -> None:
    old, new = make_instructor(), make_instructor()
    section = make_section(instructor=old)
    with django_capture_on_commit_callbacks(execute=True):
        section.instructor = new
        section.save(update_fields=["instructor"])
    assert _closed(sent, old.pk)
    assert not _closed(sent, new.pk)


def test_mon_06_ordinary_section_save_does_not_close(
    sent: Sent, django_capture_on_commit_callbacks: Any
) -> None:
    section = make_section()
    with django_capture_on_commit_callbacks(execute=True):
        section.name = "Yangi nom"
        section.save(update_fields=["name"])
    assert sent == []
