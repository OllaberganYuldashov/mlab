"""NFR-01 (#416, audit P1): guruh ko'rinishi va sanagichlar ajratilgan, indekslar qo'shilgan.

`visible_sections(user)` — faqat ko'rinish tekshiruvi (JOIN va COUNT yo'q), har endpoint va WS
ulanish shundan. `sections_with_counts(qs)` — ro'yxat va tafsilot uchun sanagichlar
(korrelyatsiyalangan Subquery: JOIN ko'paytmasi va `distinct` yo'q).
PATCH javobi ham to'g'ri sanagichlarni qaytaradi.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.audit.models import AuditLog
from apps.courses.models import LectureImage, QuizAttempt, Topic
from apps.monitoring.models import LiveStatus
from apps.sections.access import visible_sections
from apps.sections.models import AccessWindow, MembershipStatus, Section, WindowMode
from apps.sections.views import sections_with_counts
from tests.accounts.factories import make_user
from tests.sections.factories import make_instructor, make_membership, make_section

pytestmark = pytest.mark.django_db


def _populated_section() -> Section:
    """2 tasdiqlangan, 1 kutilayotgan, 1 ochiq + 1 yopiq oyna, 1 faol yordam so'rovi."""
    section = make_section()
    t1 = Topic.objects.create(course=section.course, code="M01", title="Kirish", order=1)
    t2 = Topic.objects.create(course=section.course, code="M02", title="Regressiya", order=2)
    st1, st2, st3 = make_user(), make_user(), make_user()
    make_membership(section=section, student=st1, status=MembershipStatus.APPROVED)
    make_membership(section=section, student=st2, status=MembershipStatus.APPROVED)
    make_membership(section=section, student=st3, status=MembershipStatus.PENDING)
    now = timezone.now()
    AccessWindow.objects.create(
        section=section,
        topic=t1,
        mode=WindowMode.OPEN_NOW,
        opens_at=now - timedelta(minutes=5),
        closes_at=now + timedelta(minutes=30),
    )
    AccessWindow.objects.create(section=section, topic=t2, mode=WindowMode.CLOSED)
    LiveStatus.objects.create(section=section, topic=t1, student=st1, help_requested_at=now)
    LiveStatus.objects.create(section=section, topic=t2, student=st1, help_requested_at=now)
    LiveStatus.objects.create(section=section, topic=t1, student=st2, help_requested_at=None)
    return section


def test_nfr_01_visible_sections_has_no_joins_or_counts() -> None:
    instructor = make_instructor()
    sql = str(visible_sections(instructor).query).upper()
    assert "COUNT" not in sql
    assert " JOIN " not in sql


def test_nfr_01_visible_sections_scope_by_role() -> None:
    instructor = make_instructor()
    own = make_section(instructor=instructor)
    foreign = make_section(course=own.course)
    admin = make_user(role=Role.ADMIN, direction=None)
    student = make_user(role=Role.STUDENT)
    assert list(visible_sections(instructor)) == [own]
    assert set(visible_sections(admin)) == {own, foreign}
    assert list(visible_sections(student)) == []


def test_nfr_01_counts_are_exact_without_join_fanout() -> None:
    section = _populated_section()
    row = sections_with_counts(visible_sections(section.instructor)).get(pk=section.pk)
    assert row.approved_count == 2  # type: ignore[attr-defined]
    assert row.pending_count == 1  # type: ignore[attr-defined]
    assert row.open_windows_count == 1  # type: ignore[attr-defined]
    assert row.help_queue_count == 2  # type: ignore[attr-defined]
    sql = str(sections_with_counts(Section.objects.all()).query).upper()
    assert "DISTINCT" not in sql
    assert "GROUP BY" not in sql


def test_nfr_01_patch_returns_real_counts() -> None:
    section = _populated_section()
    client = APIClient()
    client.force_authenticate(section.instructor)
    res = client.patch(f"/api/sections/{section.pk}", {"name": "Yangi nom"}, format="json")
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "Yangi nom"
    assert body["approved_count"] == 2
    assert body["pending_count"] == 1
    assert body["open_windows_count"] == 1
    assert body["help_queue_count"] == 2
    assert client.get(f"/api/sections/{section.pk}").json() == body


def test_nfr_01_patch_foreign_instructor_404() -> None:
    section = _populated_section()
    client = APIClient()
    client.force_authenticate(make_instructor())
    res = client.patch(f"/api/sections/{section.pk}", {"name": "X"}, format="json")
    assert res.status_code == 404


def test_nfr_01_list_query_count_is_constant(django_assert_max_num_queries: Any) -> None:
    section = _populated_section()
    for _ in range(3):
        make_section(instructor=section.instructor, course=section.course)
    client = APIClient()
    client.force_authenticate(section.instructor)
    with django_assert_max_num_queries(4):
        res = client.get("/api/sections")
    assert res.status_code == 200
    assert len(res.json()["results"]) == 4


def test_nfr_01_members_view_visibility_check_is_light(
    django_assert_max_num_queries: Any,
) -> None:
    section = _populated_section()
    client = APIClient()
    client.force_authenticate(section.instructor)
    with django_assert_max_num_queries(5):
        res = client.get(f"/api/sections/{section.pk}/members")
    assert res.status_code == 200


def test_nfr_01_indexes_declared() -> None:
    def names(model: Any) -> set[str]:
        return {index.name for index in model._meta.indexes}

    assert "courses_image_sha256_idx" in names(LectureImage)
    assert "audit_created_idx" in names(AuditLog)
    assert "courses_attempt_open_deadline" in names(QuizAttempt)
