"""MON-01, MON-02, MON-06 (I4-03): o'qituvchi paneli — snapshot (REST) va jonli yangilanish (WS)."""

from __future__ import annotations

import json
import time
from datetime import datetime, timedelta
from typing import Any
from unittest import mock

import pytest
from asgiref.sync import async_to_sync, sync_to_async
from asgiref.testing import ApplicationCommunicator
from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.courses.models import Topic
from apps.grading.models import (
    Assignment,
    AssignmentStep,
    Level,
    StudentAssignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Variant,
)
from apps.monitoring import service
from apps.sections.models import Membership, MembershipStatus
from config.asgi import application
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_instructor, make_membership

pytestmark = pytest.mark.django_db(transaction=True)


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


def _topic_id(membership: Membership) -> int:
    return Topic.objects.get(course=membership.section.course, code="M01").pk


def _url(membership: Membership, topic: str = "M01") -> str:
    return f"/api/sections/{membership.section_id}/monitoring?topic={topic}"


def _assignment(membership: Membership) -> Assignment:
    assignment = Assignment.objects.create(
        course=membership.section.course, code="A01", title="A", topic_code="M01", statement="s"
    )
    AssignmentStep.objects.create(assignment=assignment, order=1, key="s1", title="s1", points=1)
    Variant.objects.create(assignment=assignment, level=Level.BASIC, number=3, params={})
    return assignment


def _record(assignment: Assignment, student: User) -> StudentAssignment:
    return StudentAssignment.objects.create(
        student=student,
        assignment=assignment,
        variant=assignment.variants.get(),
        level=Level.BASIC,
        seed=1,
    )


def _submission(record: StudentAssignment, policy: str = SubmissionPolicy.ON_TIME) -> None:
    now = timezone.now()
    Submission.objects.create(
        student_assignment=record,
        code="x = 1",
        status=SubmissionStatus.DONE,
        score=100,
        final_score=100,
        result={"steps": []},
        policy=policy,
        started_at=now,
        finished_at=now,
    )


def test_mon_01_snapshot_lists_approved_students_with_tiles() -> None:
    first = _approved()
    second = _classmate(first)
    third = _classmate(first)
    make_membership(section=first.section, student=make_user())  # tasdiqlanmagan — ko'rinmaydi
    assignment = _assignment(first)
    _submission(_record(assignment, first.student))
    practice = _record(assignment, second.student)
    _submission(practice, policy=SubmissionPolicy.PRACTICE)
    _submission(practice, policy=SubmissionPolicy.PRACTICE)
    service.record(second.student.pk, first.section_id, _topic_id(first), step="s1", error="E: 1")

    client = _client(first.section.instructor)
    response = client.get(_url(first))
    assert response.status_code == 200
    body = response.json()
    assert body["topic"] == "M01"
    assert body["server_time"]
    tiles = {t["student"]["id"]: t for t in body["tiles"]}
    assert set(tiles) == {first.student.pk, second.student.pk, third.student.pk}
    assert (tiles[first.student.pk]["color"], tiles[first.student.pk]["submitted"]) == (
        "green",
        True,
    )
    busy = tiles[second.student.pk]
    assert (busy["color"], busy["step"], busy["last_error"], busy["errors_on_step"]) == (
        "blue",
        "s1",
        "E: 1",
        1,
    )
    # Mashq urinishi "topshirdi" emas, lekin urinishlar soniga kiradi.
    assert (busy["submitted"], busy["attempts"], busy["level"], busy["variant"]) == (
        False,
        2,
        "basic",
        3,
    )
    idle = tiles[third.student.pk]
    assert (idle["color"], idle["last_seen"], idle["variant"], idle["attempts"]) == (
        "gray",
        None,
        None,
        0,
    )


def test_mon_01_snapshot_query_count_does_not_grow_with_students() -> None:
    first = _approved()
    assignment = _assignment(first)
    client = _client(first.section.instructor)

    def count() -> int:
        with CaptureQueriesContext(connection) as ctx:
            assert client.get(_url(first)).status_code == 200
        return len(ctx.captured_queries)

    _record(assignment, first.student)
    few = count()
    for _ in range(5):
        other = _classmate(first)
        _submission(_record(assignment, other.student))
        service.record(other.student.pk, first.section_id, _topic_id(first), step="s1")
    assert count() == few


def test_mon_01_snapshot_only_own_section() -> None:
    first = _approved()
    stranger = _client(make_instructor())
    assert stranger.get(_url(first)).status_code == 404  # begona o'qituvchi
    assert _client(first.student).get(_url(first)).status_code == 403
    assert APIClient().get(_url(first)).status_code in (401, 403)
    admin = _client(make_user(role=Role.ADMIN, direction=None))
    assert admin.get(_url(first)).status_code == 200
    own = _client(first.section.instructor)
    assert own.get(f"/api/sections/{first.section_id}/monitoring").status_code == 400
    assert own.get(_url(first, topic="M99")).status_code == 404


class _Ws:
    def __init__(self, user: Any, section_id: int) -> None:
        self.comm = ApplicationCommunicator(
            application,
            {
                "type": "websocket",
                "path": f"/ws/sections/{section_id}/monitoring",
                "headers": [(b"host", b"localhost"), (b"origin", b"http://localhost")],
                "subprotocols": [],
                "user": user,
            },
        )

    async def connect(self) -> dict[str, Any]:
        await self.comm.send_input({"type": "websocket.connect"})
        reply: dict[str, Any] = await self.comm.receive_output(timeout=3)
        return reply

    async def receive(self, timeout: float = 5) -> Any:
        reply = await self.comm.receive_output(timeout=timeout)
        assert reply["type"] == "websocket.send"
        return json.loads(reply["text"])

    async def disconnect(self) -> None:
        await self.comm.send_input({"type": "websocket.disconnect", "code": 1000})
        await self.comm.wait(timeout=3)


def _handshake(user: Any, section_id: int) -> dict[str, Any]:
    async def run() -> dict[str, Any]:
        ws = _Ws(user, section_id)
        reply = await ws.connect()
        if reply["type"] == "websocket.accept":
            await ws.disconnect()
        return reply

    return async_to_sync(run)()


def test_mon_06_only_own_instructor_or_admin_connects() -> None:
    first = _approved()
    assert _handshake(first.section.instructor, first.section_id)["type"] == "websocket.accept"
    admin = make_user(role=Role.ADMIN, direction=None)
    assert _handshake(admin, first.section_id)["type"] == "websocket.accept"
    for user in (make_instructor(), first.student):
        reply = _handshake(user, first.section_id)
        assert (reply["type"], reply.get("code")) == ("websocket.close", 4403)
    blocked = make_instructor(must_change_password=True)
    first.section.instructor = blocked
    first.section.save(update_fields=["instructor"])
    assert _handshake(blocked, first.section_id)["code"] == 4403


def test_mon_06_activity_reaches_instructor_within_5_seconds() -> None:
    first = _approved()
    other_section = _approved()  # boshqa guruh — xabari bu panelga kelmaydi
    student = _client(first.student)

    async def scenario() -> tuple[Any, float]:
        ws = _Ws(first.section.instructor, first.section_id)
        assert (await ws.connect())["type"] == "websocket.accept"
        await sync_to_async(_client(other_section.student).post)(
            "/api/labs/M01/activity", {}, format="json"
        )
        started = time.monotonic()
        response = await sync_to_async(student.post)(
            "/api/labs/M01/activity", {"error": "ValueError: x"}, format="json"
        )
        assert response.status_code == 204
        message = await ws.receive(timeout=5)
        elapsed = time.monotonic() - started
        await ws.disconnect()
        return message, elapsed

    message, elapsed = async_to_sync(scenario)()
    assert elapsed < 5
    assert message["type"] == "monitor.tile"
    assert message["topic"] == "M01"
    tile = message["tile"]
    assert tile["student"]["id"] == first.student.pk
    assert (tile["color"], tile["last_error"]) == ("blue", "ValueError: x")


def test_mon_06_redis_down_does_not_break_activity() -> None:
    first = _approved()
    with mock.patch("apps.sections.realtime._send", side_effect=ConnectionError("redis")):
        response = _client(first.student).post("/api/labs/M01/activity", {}, format="json")
    assert response.status_code == 204
    tile = _client(first.section.instructor).get(_url(first)).json()["tiles"][0]
    assert tile["color"] == "blue"
    assert timezone.now() - datetime.fromisoformat(tile["last_seen"]) < timedelta(minutes=1)


def test_mon_07_snapshot_lists_assignment_steps_in_order() -> None:
    first = _approved()
    assignment = _assignment(first)
    AssignmentStep.objects.create(assignment=assignment, order=3, key="s3", title="Uch", points=1)
    AssignmentStep.objects.create(assignment=assignment, order=2, key="s2", title="Ikki", points=1)
    body = _client(first.section.instructor).get(_url(first)).json()
    assert body["steps"] == [
        {"key": "s1", "title": "s1"},
        {"key": "s2", "title": "Ikki"},
        {"key": "s3", "title": "Uch"},
    ]
    # Topshiriq yo'q mavzu — bo'sh ro'yxat (grafik faqat qadamsiz holatni ko'rsatadi).
    Assignment.objects.all().delete()
    assert _client(first.section.instructor).get(_url(first)).json()["steps"] == []
