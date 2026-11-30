"""MON-04 (I4-06): "Qo'l ko'tarish" — talaba yordam so'raydi, o'qituvchi "ko'rildi" qiladi."""

from __future__ import annotations

from datetime import timedelta
from typing import Any
from unittest import mock

import pytest
from django.core.cache import cache
from django.utils import timezone

from apps.accounts.models import Role
from apps.courses.models import Topic
from apps.monitoring import service
from apps.monitoring.models import LiveStatus
from apps.sections.models import AccessWindow, Membership, MembershipStatus
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_instructor, make_membership

pytestmark = pytest.mark.django_db

URL = "/api/labs/M01/help"


@pytest.fixture(autouse=True)
def _clean_cache() -> Any:
    cache.clear()
    yield
    cache.clear()


def _classmate(first: Membership) -> Membership:
    other = make_membership(section=first.section, student=make_user())
    other.status = MembershipStatus.APPROVED
    other.decided_at = timezone.now()
    other.decided_by = first.section.instructor
    other.save()
    return other


def _seen_url(membership: Membership, student_id: int | None = None) -> str:
    sid = membership.student_id if student_id is None else student_id
    return f"/api/sections/{membership.section_id}/monitoring/help/{sid}/seen"


def _tiles(membership: Membership) -> list[dict[str, Any]]:
    client = _client(membership.section.instructor)
    response = client.get(f"/api/sections/{membership.section_id}/monitoring?topic=M01")
    assert response.status_code == 200
    tiles: list[dict[str, Any]] = response.json()["tiles"]
    return tiles


def test_mon_04_student_requests_help_tile_turns_red() -> None:
    membership = _approved()
    response = _client(membership.student).post(URL)
    assert response.status_code == 200
    body = response.json()
    assert body["requested_at"] is not None
    assert body["seen_at"] is None
    [tile] = _tiles(membership)
    assert tile["color"] == "red"
    assert tile["help_requested_at"] is not None


def test_mon_04_repeated_request_is_idempotent_keeps_queue_time() -> None:
    membership = _approved()
    client = _client(membership.student)
    first = client.post(URL).json()["requested_at"]
    second = client.post(URL).json()["requested_at"]
    assert first == second
    assert LiveStatus.objects.count() == 1


def test_mon_04_student_cancels_and_cancel_is_idempotent() -> None:
    membership = _approved()
    client = _client(membership.student)
    client.post(URL)
    for _ in range(2):
        response = client.delete(URL)
        assert response.status_code == 200
        assert response.json()["requested_at"] is None
    assert _tiles(membership)[0]["help_requested_at"] is None


def test_mon_04_get_returns_own_state() -> None:
    membership = _approved()
    client = _client(membership.student)
    assert client.get(URL).json() == {"requested_at": None, "seen_at": None}
    client.post(URL)
    assert client.get(URL).json()["requested_at"] is not None


def test_mon_04_closed_lab_rejects_new_request_but_allows_cancel() -> None:
    membership = _approved()
    client = _client(membership.student)
    client.post(URL)
    AccessWindow.objects.filter(section=membership.section).delete()
    response = client.post(URL)
    assert response.status_code == 403
    assert response.json()["code"] == "lab_closed"
    assert client.delete(URL).status_code == 200


def test_mon_04_non_student_and_non_member_rejected() -> None:
    membership = _approved()
    assert _client(membership.section.instructor).post(URL).status_code == 403
    assert _client(make_user()).post(URL).status_code == 403
    assert _client(membership.student).post("/api/labs/M99/help").status_code == 404


def test_mon_04_queue_order_follows_request_time() -> None:
    first = _approved()
    second = _classmate(first)
    topic = Topic.objects.get(course=first.section.course, code="M01")
    now = timezone.now()
    service.request_help(second.student_id, first.section_id, topic.pk, now=now)
    service.request_help(first.student_id, first.section_id, topic.pk, now=now + timedelta(1))
    tiles = {t["student"]["id"]: t for t in _tiles(first)}
    assert (
        tiles[second.student_id]["help_requested_at"] < tiles[first.student_id]["help_requested_at"]
    )


def test_mon_04_instructor_marks_seen_removes_from_queue() -> None:
    membership = _approved()
    _client(membership.student).post(URL)
    instructor = _client(membership.section.instructor)
    response = instructor.post(_seen_url(membership), {"topic": "M01"}, format="json")
    assert response.status_code == 200
    assert response.json()["help_requested_at"] is None
    assert response.json()["color"] != "red"
    state = _client(membership.student).get(URL).json()
    assert state["requested_at"] is None
    assert state["seen_at"] is not None
    # Takroriy "ko'rildi" — zararsiz.
    again = instructor.post(_seen_url(membership), {"topic": "M01"}, format="json")
    assert again.status_code == 200


def test_mon_04_new_request_after_seen_clears_seen_mark() -> None:
    membership = _approved()
    client = _client(membership.student)
    client.post(URL)
    _client(membership.section.instructor).post(
        _seen_url(membership), {"topic": "M01"}, format="json"
    )
    body = client.post(URL).json()
    assert body["requested_at"] is not None
    assert body["seen_at"] is None


def test_mon_04_foreign_instructor_cannot_mark_seen_idor() -> None:
    membership = _approved()
    _client(membership.student).post(URL)
    stranger = _client(make_instructor())
    response = stranger.post(_seen_url(membership), {"topic": "M01"}, format="json")
    assert response.status_code == 404
    assert LiveStatus.objects.get().help_requested_at is not None


def test_mon_04_student_of_other_section_is_404() -> None:
    membership = _approved()
    outsider = _approved()
    instructor = _client(membership.section.instructor)
    url = _seen_url(membership, student_id=outsider.student_id)
    assert instructor.post(url, {"topic": "M01"}, format="json").status_code == 404


def test_mon_04_student_cannot_mark_seen() -> None:
    membership = _approved()
    client = _client(membership.student)
    client.post(URL)
    assert client.post(_seen_url(membership), {"topic": "M01"}, format="json").status_code == 403


def test_mon_04_admin_can_mark_seen_and_topic_required() -> None:
    membership = _approved()
    _client(membership.student).post(URL)
    admin = _client(make_user(role=Role.ADMIN, direction=None))
    assert admin.post(_seen_url(membership), {}, format="json").status_code == 400
    assert admin.post(_seen_url(membership), {"topic": "M99"}, format="json").status_code == 404
    assert admin.post(_seen_url(membership), {"topic": "M01"}, format="json").status_code == 200


def test_mon_04_changes_are_published_to_panel() -> None:
    membership = _approved()
    with mock.patch("apps.monitoring.views.realtime.publish_tile") as publish:
        _client(membership.student).post(URL)
        _client(membership.section.instructor).post(
            _seen_url(membership), {"topic": "M01"}, format="json"
        )
        _client(membership.student).delete(URL)
    assert publish.call_count == 3
    assert publish.call_args_list[0].args[2]["color"] == "red"
