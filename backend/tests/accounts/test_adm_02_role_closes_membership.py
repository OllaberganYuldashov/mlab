"""ADM-02, SEC-07 (#564, #538 F9): talaba roli o'zgarganda faol a'zolik yopiladi.

Oldin talabani o'qituvchi qilganda tasdiqlangan a'zolik qolardi: monitor plitkasi va chat
qabul qiluvchilarida "instructor" ko'rinardi.
"""

from __future__ import annotations

from typing import Any

import pytest
from django.test import Client
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.audit.models import Action, AuditLog
from apps.sections.models import Membership, MembershipStatus
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved
from tests.sections.factories import make_instructor, make_membership

pytestmark = pytest.mark.django_db


def _boss(client: Client) -> User:
    boss = make_user(role=Role.SUPER_ADMIN, is_superuser=True, direction=None)
    client.force_login(boss)
    return boss


def _promote(client: Client, user: User, role: Role = Role.INSTRUCTOR) -> Any:
    data: dict[str, Any] = {"full_name": user.full_name, "role": role, "is_active": "on"}
    if role == Role.INSTRUCTOR:
        data["student_limit"] = "25"
    return client.post(f"/admin/accounts/user/{user.pk}/change/", data)


def _monitor_ids(membership: Membership) -> list[int]:
    api = APIClient()
    api.force_authenticate(membership.section.instructor)
    body = api.get(f"/api/sections/{membership.section_id}/monitoring?topic=M01").json()
    return [t["student"]["id"] for t in body["tiles"]]


def test_adm_02_student_to_instructor_removes_membership(client: Client) -> None:
    membership = _approved()
    student = membership.student
    assert student.pk in _monitor_ids(membership)
    boss = _boss(client)
    assert _promote(client, student).status_code == 302
    membership.refresh_from_db()
    assert membership.status == MembershipStatus.REMOVED
    assert membership.decided_by == boss
    entry = AuditLog.objects.get(action=Action.MEMBERSHIP_REMOVED, target_id=str(membership.pk))
    assert entry.actor == boss
    assert entry.after == {"status": "removed", "reason": "role_changed"}
    assert not Membership.objects.approved().filter(student=student).exists()
    assert student.pk not in _monitor_ids(membership)


def test_adm_02_pending_membership_closed_too(client: Client) -> None:
    pending = make_membership()
    _boss(client)
    _promote(client, pending.student, Role.ADMIN)
    pending.refresh_from_db()
    assert pending.status == MembershipStatus.REMOVED


def test_adm_02_instructor_to_student_creates_no_membership(client: Client) -> None:
    instructor = make_instructor()
    _boss(client)
    response = client.post(
        f"/admin/accounts/user/{instructor.pk}/change/",
        {
            "full_name": instructor.full_name,
            "role": Role.STUDENT,
            "direction": make_user().direction_id,
            "is_active": "on",
        },
    )
    assert response.status_code == 302
    instructor.refresh_from_db()
    assert instructor.role == Role.STUDENT
    assert not Membership.objects.filter(student=instructor).exists()
    assert not AuditLog.objects.filter(action=Action.MEMBERSHIP_REMOVED).exists()


def test_adm_02_non_role_edit_keeps_membership(client: Client) -> None:
    membership = _approved()
    student = membership.student
    _boss(client)
    client.post(
        f"/admin/accounts/user/{student.pk}/change/",
        {
            "full_name": "Yangi Ism",
            "role": Role.STUDENT,
            "direction": student.direction_id,
            "is_active": "on",
        },
    )
    membership.refresh_from_db()
    assert membership.status == MembershipStatus.APPROVED
