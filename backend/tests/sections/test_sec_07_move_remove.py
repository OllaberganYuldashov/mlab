"""SEC-07 (I1-06): talabani o'z boshqa guruhiga o'tkazish yoki chiqarish; tarix saqlanadi."""

from __future__ import annotations

from typing import Any

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.audit.models import Action, AuditLog
from apps.courses.models import Topic
from apps.labs.models import LabWork
from apps.sections.models import Membership, MembershipStatus
from tests.sections.factories import (
    decide_membership,
    make_instructor,
    make_membership,
    make_section,
)

pytestmark = pytest.mark.django_db


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def _approved(**fields: Any) -> Membership:
    return decide_membership(make_membership(**fields))


def _move(user: User, membership: Membership, target: int) -> Any:
    return _client(user).post(
        f"/api/sections/{membership.section_id}/members/{membership.pk}/move",
        {"target_section": target},
        format="json",
    )


def _remove(user: User, membership: Membership) -> Any:
    return _client(user).post(
        f"/api/sections/{membership.section_id}/members/{membership.pk}/remove"
    )


def test_sec_07_move_to_own_other_section_keeps_history() -> None:
    membership = _approved()
    instructor = membership.section.instructor
    target = make_section(instructor=instructor)
    response = _move(instructor, membership, target.pk)
    assert response.status_code == 200
    membership.refresh_from_db()
    assert membership.status == MembershipStatus.REMOVED
    new = Membership.objects.get(student=membership.student, status=MembershipStatus.APPROVED)
    assert new.section == target
    assert response.json()["id"] == new.pk
    assert Membership.objects.filter(student=membership.student).count() == 2
    entry = AuditLog.objects.get(action=Action.MEMBERSHIP_MOVED)
    assert entry.before == {"section": membership.section_id}
    assert entry.after == {"section": target.pk, "lab_works_moved": 0, "lab_works_kept": 0}


def test_sec_07_cannot_move_to_foreign_section() -> None:
    membership = _approved()
    foreign = make_section()
    response = _move(membership.section.instructor, membership, foreign.pk)
    assert response.status_code == 404
    membership.refresh_from_db()
    assert membership.status == MembershipStatus.APPROVED


def test_sec_07_move_respects_target_capacity() -> None:
    membership = _approved()
    target = make_section(instructor=membership.section.instructor, capacity=1)
    _approved(section=target)
    response = _move(membership.section.instructor, membership, target.pk)
    assert response.status_code == 409
    assert response.json()["code"] == "section_full"
    membership.refresh_from_db()
    assert membership.status == MembershipStatus.APPROVED


def test_sec_07_move_to_same_section_rejected() -> None:
    membership = _approved()
    response = _move(membership.section.instructor, membership, membership.section_id)
    assert response.status_code == 400


def test_sec_07_only_approved_can_be_moved() -> None:
    membership = make_membership()  # pending
    target = make_section(instructor=membership.section.instructor)
    assert _move(membership.section.instructor, membership, target.pk).status_code == 404


def test_sec_07_remove_marks_removed_and_audits() -> None:
    membership = _approved()
    response = _remove(membership.section.instructor, membership)
    assert response.status_code == 204
    membership.refresh_from_db()
    assert membership.status == MembershipStatus.REMOVED
    assert membership.decided_by == membership.section.instructor
    entry = AuditLog.objects.get(action=Action.MEMBERSHIP_REMOVED)
    assert entry.before == {"status": "approved"}
    assert entry.after == {"status": "removed"}


def test_sec_07_foreign_instructor_cannot_move_or_remove() -> None:
    membership = _approved()
    stranger = make_instructor()
    own = make_section(instructor=stranger)
    assert _move(stranger, membership, own.pk).status_code == 404
    assert _remove(stranger, membership).status_code == 404
    membership.refresh_from_db()
    assert membership.status == MembershipStatus.APPROVED


def test_sec_07_membership_id_must_belong_to_url_section() -> None:
    membership = _approved()
    instructor = membership.section.instructor
    other_own = make_section(instructor=instructor)
    response = _client(instructor).post(
        f"/api/sections/{other_own.pk}/members/{membership.pk}/remove"
    )
    assert response.status_code == 404


def test_sec_07_student_cannot_move_self() -> None:
    membership = _approved()
    target = make_section(instructor=membership.section.instructor)
    assert _move(membership.student, membership, target.pk).status_code == 403


def _work(
    membership: Membership, topic: Topic, text: str, section_id: int | None = None
) -> LabWork:
    return LabWork.objects.create(
        student=membership.student,
        section_id=section_id or membership.section_id,
        topic=topic,
        notebook={"cells": [{"type": "code", "source": text}]},
    )


def test_sec_07_move_carries_saved_lab_works_to_new_section() -> None:
    # #415: ko'chirilgan talabaning saqlangan notebook'i yangi guruhda ochiladi (SEC-07).
    membership = _approved()
    instructor = membership.section.instructor
    target = make_section(instructor=instructor)
    topic = Topic.objects.create(course=membership.section.course, code="M01", title="T", order=1)
    work = _work(membership, topic, "x = 1")

    assert _move(instructor, membership, target.pk).status_code == 200

    work.refresh_from_db()
    assert work.section_id == target.pk
    assert work.notebook["cells"][0]["source"] == "x = 1"
    entry = AuditLog.objects.get(action=Action.MEMBERSHIP_MOVED)
    assert entry.after == {"section": target.pk, "lab_works_moved": 1, "lab_works_kept": 0}


def test_sec_07_move_keeps_both_works_on_conflict_without_deleting() -> None:
    # Talaba avval target guruhda ishlagan (qaytib kelyapti): hech bir ish o'chirilmaydi.
    membership = _approved()
    instructor = membership.section.instructor
    target = make_section(instructor=instructor)
    course = membership.section.course
    m01 = Topic.objects.create(course=course, code="M01", title="T1", order=1)
    m02 = Topic.objects.create(course=course, code="M02", title="T2", order=2)
    old_target = _work(membership, m01, "eski", section_id=target.pk)
    source_m01 = _work(membership, m01, "yangi")
    source_m02 = _work(membership, m02, "m02")

    assert _move(instructor, membership, target.pk).status_code == 200

    assert LabWork.objects.filter(student=membership.student).count() == 3
    old_target.refresh_from_db()
    source_m01.refresh_from_db()
    source_m02.refresh_from_db()
    assert old_target.section_id == target.pk
    assert source_m01.section_id == membership.section_id  # to'qnashuv: joyida qoladi
    assert source_m02.section_id == target.pk
    entry = AuditLog.objects.get(action=Action.MEMBERSHIP_MOVED)
    assert entry.after == {"section": target.pk, "lab_works_moved": 1, "lab_works_kept": 1}


def test_sec_07_remove_does_not_touch_lab_works() -> None:
    membership = _approved()
    topic = Topic.objects.create(course=membership.section.course, code="M01", title="T", order=1)
    work = _work(membership, topic, "x = 1")
    assert _remove(membership.section.instructor, membership).status_code in (200, 204)
    work.refresh_from_db()
    assert work.section_id == membership.section_id
