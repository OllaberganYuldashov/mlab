"""UI-12 (#356; MON-01, SEC): o'qituvchi bosh sahifasi uchun guruh xulosasi hisoblagichlari."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from django.db.models.functions import Now
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.courses.models import Topic
from apps.monitoring.models import LiveStatus
from apps.sections.models import AccessWindow, MembershipStatus, WindowMode
from tests.accounts.factories import make_user
from tests.sections.factories import make_instructor, make_membership, make_section

pytestmark = pytest.mark.django_db


def test_section_list_includes_summary_counts_without_n_plus_1(
    django_assert_max_num_queries: Any,
) -> None:
    instructor = make_instructor()
    other = make_instructor()
    sec1 = make_section(instructor=instructor, name="ML-01")
    sec2 = make_section(instructor=instructor, name="ML-02", course=sec1.course)
    foreign = make_section(instructor=other, name="Begona", course=sec1.course)

    t1 = Topic.objects.create(course=sec1.course, code="M01", title="Kirish", order=1)
    t2 = Topic.objects.create(course=sec1.course, code="M02", title="Regressiya", order=2)
    t3 = Topic.objects.create(course=sec1.course, code="M03", title="Tasniflash", order=3)

    # sec1: 2 tasdiqlangan, 1 kutilayotgan; 1 ochiq oyna, 1 yopiq, 1 kelajak; 1 faol yordam so'rovi.
    st1 = make_user()
    st2 = make_user()
    st3 = make_user()
    make_membership(
        section=sec1,
        student=st1,
        status=MembershipStatus.APPROVED,
        decided_at=Now(),
        decided_by=instructor,
    )
    make_membership(
        section=sec1,
        student=st2,
        status=MembershipStatus.APPROVED,
        decided_at=Now(),
        decided_by=instructor,
    )
    make_membership(section=sec1, student=st3, status=MembershipStatus.PENDING)

    now = timezone.now()
    AccessWindow.objects.create(
        section=sec1,
        topic=t1,
        mode=WindowMode.OPEN_NOW,
        opens_at=now - timedelta(minutes=10),
        closes_at=now + timedelta(minutes=30),
    )
    AccessWindow.objects.create(section=sec1, topic=t2, mode=WindowMode.CLOSED)
    AccessWindow.objects.create(
        section=sec1,
        topic=t3,
        mode=WindowMode.SCHEDULED,
        opens_at=now + timedelta(hours=2),
        closes_at=now + timedelta(hours=3),
    )
    # Faol yordam so'rovi + ko'rilgan (navbatda emas) yozuv.
    LiveStatus.objects.create(
        section=sec1, topic=t1, student=st1, help_requested_at=now - timedelta(minutes=2)
    )
    LiveStatus.objects.create(
        section=sec1, topic=t1, student=st2, help_requested_at=None, help_seen_at=now
    )
    # Begona guruhdagi ma'lumot aralashmasligi kerak.
    make_membership(section=foreign, student=make_user(), status=MembershipStatus.PENDING)

    client = APIClient()
    client.force_authenticate(instructor)
    with django_assert_max_num_queries(4):
        res = client.get("/api/sections")
    assert res.status_code == 200
    rows = {r["id"]: r for r in res.json()["results"]}
    assert set(rows.keys()) == {sec1.id, sec2.id}

    assert rows[sec1.id]["approved_count"] == 2
    assert rows[sec1.id]["pending_count"] == 1
    assert rows[sec1.id]["open_windows_count"] == 1
    assert rows[sec1.id]["help_queue_count"] == 1

    assert rows[sec2.id]["approved_count"] == 0
    assert rows[sec2.id]["pending_count"] == 0
    assert rows[sec2.id]["open_windows_count"] == 0
    assert rows[sec2.id]["help_queue_count"] == 0


def test_section_summary_idor_and_student_forbidden() -> None:
    instructor = make_instructor()
    make_section(instructor=instructor, name="ML-01")
    student = make_user(role=Role.STUDENT)

    client = APIClient()
    client.force_authenticate(student)
    assert client.get("/api/sections").status_code == 403

    other = make_instructor()
    client.force_authenticate(other)
    res = client.get("/api/sections")
    assert res.status_code == 200
    assert res.json()["results"] == []
