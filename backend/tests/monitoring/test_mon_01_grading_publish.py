"""MON-01 (#436): baholash yakuni jonli monitoringga yetadi; `window.changed` da `proctored`."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest import mock

import pytest
from django.core.cache import cache

from apps.accounts.models import Role
from apps.courses.models import Topic
from apps.grading import service
from apps.grading.content import import_labs
from apps.grading.models import Assignment, Submission
from apps.grading.sandbox import fake
from apps.sections.models import Membership
from apps.sections.window_views import change_window
from tests.accounts.factories import make_user
from tests.grading.test_agr_07_assignment_import import content  # noqa: F401  (fixture)
from tests.labs.test_lab_05_autosave import _approved, _client

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.responses.clear()
    fake.calls.clear()
    yield
    cache.clear()


@pytest.fixture
def membership(content: Path) -> Membership:  # noqa: F811
    membership = _approved()
    Topic.objects.create(course=membership.section.course, code="M02", title="T2", order=2)
    import_labs(content, membership.section.course)
    Assignment.objects.update(topic_code="M01")
    return membership


def _submit(membership: Membership) -> int:
    response = _client(membership.student).post(
        "/api/labs/M01/submissions", {"code": "df = 1"}, format="json"
    )
    assert response.status_code == 202
    return int(response.json()["id"])


def test_mon_01_grading_done_publishes_student_tile(
    membership: Membership, django_capture_on_commit_callbacks: Any
) -> None:
    sid = _submit(membership)
    with (
        mock.patch("apps.monitoring.realtime.publish_tile") as publish,
        django_capture_on_commit_callbacks(execute=True),
    ):
        assert service.grade(sid) == "done"
    assert Submission.objects.get(pk=sid).status == "done"
    publish.assert_called_once()
    section_id, topic_code, tile = publish.call_args.args
    assert (section_id, topic_code) == (membership.section_id, "M01")
    assert tile["student"]["id"] == membership.student_id
    assert tile["attempts"] == 1


def test_mon_01_grading_skipped_does_not_publish(
    membership: Membership, django_capture_on_commit_callbacks: Any
) -> None:
    sid = _submit(membership)
    service.grade(sid)
    with (
        mock.patch("apps.monitoring.realtime.publish_tile") as publish,
        django_capture_on_commit_callbacks(execute=True),
    ):
        assert service.grade(sid) == "skipped"  # allaqachon baholangan
    publish.assert_not_called()


def test_mon_01_publish_failure_does_not_break_grading(
    membership: Membership,
    caplog: pytest.LogCaptureFixture,
    django_capture_on_commit_callbacks: Any,
) -> None:
    sid = _submit(membership)
    with (
        mock.patch("apps.monitoring.realtime.publish_student", side_effect=RuntimeError("redis")),
        django_capture_on_commit_callbacks(execute=True),
    ):
        assert service.grade(sid) == "done"
    assert Submission.objects.get(pk=sid).status == "done"
    assert any(
        getattr(r, "event", "") == "grading.monitor_publish_failed" for r in caplog.records
    )


def test_mon_01_window_changed_payload_has_proctored() -> None:
    membership = _approved()
    section = membership.section
    topic = Topic.objects.get(course=section.course, code="M01")
    instructor = make_user(role=Role.INSTRUCTOR, direction=None)
    sent: list[dict[str, Any]] = []
    with mock.patch(
        "apps.sections.window_views.realtime.window_changed",
        side_effect=lambda _sid, payload: sent.append(payload),
    ):
        change_window(instructor, section, topic, {"proctored": True})
    assert sent[-1]["topic"] == "M01"
    assert sent[-1]["proctored"] is True
