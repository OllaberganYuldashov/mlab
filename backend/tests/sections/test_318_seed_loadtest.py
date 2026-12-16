"""#318: yuklama sinovi guruhi — soxta talabalar, ochiq oynalar, idempotent, prod'da yo'q."""

from __future__ import annotations

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Consent, Role, User
from apps.courses.models import Topic
from apps.sections.models import AccessWindow, Membership, MembershipStatus, Section
from apps.sections.windows import window_state
from loadtest import scenario
from tests.sections.factories import make_course

pytestmark = pytest.mark.django_db


def _course_with_topics() -> None:
    course = make_course()
    for i in (1, 2):
        Topic.objects.create(course=course, code=f"M0{i}", title=f"T{i}", order=i)


def test_318_seed_loadtest_creates_section_with_n_approved_students() -> None:
    _course_with_topics()
    call_command("seed_loadtest", "--students", "5")
    section = Section.objects.get()
    assert section.instructor.hemis_id == scenario.INSTRUCTOR_ID
    assert section.instructor.role == Role.INSTRUCTOR
    members = Membership.objects.filter(section=section, status=MembershipStatus.APPROVED)
    assert sorted(m.student.hemis_id for m in members) == [
        scenario.student_hemis_id(i) for i in range(1, 6)
    ]
    assert Consent.objects.count() == 5
    states = {window_state(w, timezone.now()).status for w in AccessWindow.objects.all()}
    assert states == {"open"}


def test_318_seed_loadtest_is_idempotent_and_grows() -> None:
    _course_with_topics()
    call_command("seed_loadtest", "--students", "3")
    call_command("seed_loadtest", "--students", "3")
    assert User.objects.filter(role=Role.STUDENT).count() == 3
    call_command("seed_loadtest", "--students", "4")
    assert User.objects.filter(role=Role.STUDENT).count() == 4
    assert Membership.objects.count() == 4
    assert Section.objects.count() == 1
    assert AccessWindow.objects.count() == 2


def test_318_load_student_and_instructor_can_log_in() -> None:
    _course_with_topics()
    call_command("seed_loadtest", "--students", "2")
    student = APIClient()
    login = student.post(
        scenario.LOGIN, scenario.login_body(scenario.student_hemis_id(2)), format="json"
    )
    assert login.status_code == 200
    assert student.get(scenario.lab_work("M01")).json()["policy"] == "on_time"
    teacher = APIClient()
    assert (
        teacher.post(
            scenario.LOGIN, scenario.login_body(scenario.INSTRUCTOR_ID), format="json"
        ).status_code
        == 200
    )
    section_id = Section.objects.get().pk
    resp = teacher.get(scenario.section_monitoring(section_id), {"topic": "M01"})
    assert resp.status_code == 200
    assert len(resp.json()["tiles"]) == 2


@pytest.mark.parametrize("count", ["0", "501"])
def test_318_seed_loadtest_rejects_bad_count(count: str) -> None:
    _course_with_topics()
    with pytest.raises(CommandError, match="--students"):
        call_command("seed_loadtest", "--students", count)
    assert not User.objects.exists()


def test_318_seed_loadtest_refused_in_prod_and_without_content() -> None:
    with pytest.raises(CommandError, match="import_content"):
        call_command("seed_loadtest")
    _course_with_topics()
    with (
        override_settings(SETTINGS_MODULE="config.settings.prod"),
        pytest.raises(CommandError, match="prod"),
    ):
        call_command("seed_loadtest")
    assert not User.objects.exists()
