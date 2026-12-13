"""MON-09, MON-10 (#569): jonli panel — guruh talabalari onlayn/oflayn va joriy faoliyat.

Talaba: `POST /api/me/presence {kind, topic, step, path}` (faqat o'zi; har sahifadan, laboratoriya
ham — `kind=lab`). O'qituvchi: `GET /api/sections/{id}/presence` (faqat o'z guruhi — begona 404) va
`GET /api/me/live-count` (o'z guruhlaridagi onlaynlar). O'zgarish — WS `presence.changed` (MON-06).
"""

from __future__ import annotations

import time
from datetime import timedelta
from typing import Any
from unittest import mock

import pytest
from asgiref.sync import async_to_sync, sync_to_async
from django.core.cache import cache
from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.courses.models import Topic
from apps.monitoring import presence
from apps.monitoring.models import StudentPresence
from apps.sections.models import Membership
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.monitoring.test_mon_06_channel import _Ws
from tests.sections.factories import (
    decide_membership,
    make_course,
    make_instructor,
    make_membership,
)

pytestmark = pytest.mark.django_db

ME = "/api/me/presence"
LIVE = "/api/me/live-count"


@pytest.fixture(autouse=True)
def _clean_cache() -> Any:
    cache.clear()
    yield
    cache.clear()


def _classmate(first: Membership) -> Membership:
    return decide_membership(make_membership(section=first.section, student=make_user()))


def _list_url(membership: Membership) -> str:
    return f"/api/sections/{membership.section_id}/presence"


def _beat(client: APIClient, **body: Any) -> Any:
    return client.post(ME, body, format="json")


def _row(payload: dict[str, Any], student_id: int) -> dict[str, Any]:
    return next(r for r in payload["students"] if r["student"]["id"] == student_id)


# --- talaba: kontekst yuborish ---


def test_mon_09_student_heartbeat_records_context() -> None:
    first = _approved()
    response = _beat(
        _client(first.student), kind="lecture", topic="M01", step="3", path="/topics/M01"
    )
    assert response.status_code == 204
    row = StudentPresence.objects.get()
    assert (
        row.student_id,
        row.kind,
        (row.topic.code if row.topic else None),
        row.step,
        row.path,
    ) == (
        first.student.pk,
        "lecture",
        "M01",
        "3",
        "/topics/M01",
    )
    assert timezone.now() - row.last_seen < timedelta(seconds=5)


def test_mon_09_other_kind_without_topic_and_path_redacted() -> None:
    first = _approved()
    client = _client(first.student)
    token = "A" * 40
    assert _beat(client, kind="other", path=f"/reset/{token}?x=1").status_code == 204
    row = StudentPresence.objects.get()
    assert (row.kind, row.topic_id, row.path) == ("other", None, "/reset/[REDACTED]")


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"kind": "game"},
        {"kind": "lecture"},  # mavzusiz faqat "other"
        {"kind": "lab", "topic": "M99"},
        {"kind": "lecture", "topic": "M01", "step": "bad step!"},
        {"kind": "lecture", "topic": "M01", "step": "x" * 33},
        {"kind": "other", "path": "javascript:alert(1)"},
        {"kind": "other", "path": "/" + "a" * 300},
    ],
)
def test_mon_09_invalid_context_rejected(body: dict[str, Any]) -> None:
    first = _approved()
    assert _beat(_client(first.student), **body).status_code == 400
    assert not StudentPresence.objects.exists()


def test_mon_09_foreign_course_topic_rejected() -> None:
    first = _approved()
    Topic.objects.create(course=make_course(), code="X01", title="X", order=1)
    response = _beat(_client(first.student), kind="lab", topic="X01")
    assert response.status_code == 400
    assert not StudentPresence.objects.exists()


def test_mon_09_only_approved_student_can_send() -> None:
    first = _approved()
    pending = make_membership(section=first.section, student=make_user())
    assert _beat(_client(pending.student), kind="other").status_code == 403
    assert _beat(_client(first.section.instructor), kind="other").status_code == 403
    assert APIClient().post(ME, {"kind": "other"}, format="json").status_code in (401, 403)
    assert not StudentPresence.objects.exists()


def test_mon_09_body_ids_ignored_own_row_only() -> None:
    first = _approved()
    mate = _classmate(first)
    assert _beat(_client(first.student), kind="other", student=mate.student.pk).status_code == 204
    assert list(StudentPresence.objects.values_list("student_id", flat=True)) == [first.student.pk]


def test_mon_09_presence_throttled() -> None:
    first = _approved()
    client = _client(first.student)
    with override_settings(PRESENCE_RATE="2/min"):
        assert _beat(client, kind="other").status_code == 204
        assert _beat(client, kind="other").status_code == 204
        assert _beat(client, kind="other").status_code == 429


# --- o'qituvchi: guruh ro'yxati ---


def test_mon_09_section_presence_online_offline_and_activity() -> None:
    first = _approved()
    mate = _classmate(first)
    idle = _classmate(first)
    _beat(_client(first.student), kind="lecture", topic="M01", step="2")
    _beat(_client(mate.student), kind="quiz", topic="M01")
    StudentPresence.objects.filter(student=mate.student).update(
        last_seen=timezone.now() - presence.ONLINE_WINDOW - timedelta(seconds=1)
    )
    response = _client(first.section.instructor).get(_list_url(first))
    assert response.status_code == 200
    payload = response.json()
    assert payload["online_window_seconds"] == 60
    assert len(payload["students"]) == 3
    on = _row(payload, first.student.pk)
    assert on["online"] is True
    assert on["activity"] == {"kind": "lecture", "topic": "M01", "step": "2", "path": ""}
    assert on["student"]["full_name"] == first.student.full_name
    off = _row(payload, mate.student.pk)
    assert (off["online"], off["activity"]) == (False, None)
    assert off["last_seen"] is not None
    never = _row(payload, idle.student.pk)
    assert (never["online"], never["last_seen"], never["activity"]) == (False, None, None)


def test_mon_09_section_presence_idor_foreign_instructor_404() -> None:
    first = _approved()
    _beat(_client(first.student), kind="other")
    assert _client(make_instructor()).get(_list_url(first)).status_code == 404
    assert _client(first.student).get(_list_url(first)).status_code == 403
    admin = make_user(role=Role.ADMIN, direction=None)
    assert _client(admin).get(_list_url(first)).status_code == 200


def test_mon_09_section_presence_excludes_other_sections_and_pending() -> None:
    first = _approved()
    stranger = _approved()
    make_membership(section=first.section, student=make_user())  # pending
    _beat(_client(stranger.student), kind="other")
    payload = _client(first.section.instructor).get(_list_url(first)).json()
    assert [r["student"]["id"] for r in payload["students"]] == [first.student.pk]


def test_mon_09_section_presence_query_count_constant() -> None:
    first = _approved()
    _beat(_client(first.student), kind="lab", topic="M01")
    client = _client(first.section.instructor)
    with CaptureQueriesContext(connection) as small:
        assert client.get(_list_url(first)).status_code == 200
    for _ in range(5):
        mate = _classmate(first)
        _beat(_client(mate.student), kind="lecture", topic="M01", step="1")
    with CaptureQueriesContext(connection) as big:
        assert client.get(_list_url(first)).status_code == 200
    assert len(big.captured_queries) == len(small.captured_queries)


# --- o'qituvchi: "Jonli (N)" chipi ---


def test_mon_10_live_count_only_own_sections_online() -> None:
    first = _approved()
    mate = _classmate(first)
    instructor = first.section.instructor
    second = _approved(instructor=instructor)  # o'sha o'qituvchining boshqa guruhi
    stranger = _approved()  # begona o'qituvchi guruhi
    for m in (first, second, stranger):
        _beat(_client(m.student), kind="other")
    _beat(_client(mate.student), kind="other")
    StudentPresence.objects.filter(student=mate.student).update(
        last_seen=timezone.now() - timedelta(minutes=5)
    )
    payload = _client(instructor).get(LIVE).json()
    assert payload["count"] == 2
    ids = {r["student"]["id"] for r in payload["students"]}
    assert ids == {first.student.pk, second.student.pk}
    sections = {r["section"]["id"] for r in payload["students"]}
    assert sections == {first.section_id, second.section_id}


def test_mon_10_live_count_forbidden_for_students() -> None:
    first = _approved()
    assert _client(first.student).get(LIVE).status_code == 403
    assert _client(make_instructor()).get(LIVE).json() == {"count": 0, "students": []}


def test_mon_10_live_count_query_count_constant() -> None:
    first = _approved()
    _beat(_client(first.student), kind="other")
    client = _client(first.section.instructor)
    with CaptureQueriesContext(connection) as small:
        client.get(LIVE)
    for _ in range(4):
        _beat(_client(_classmate(first).student), kind="lab", topic="M01")
    with CaptureQueriesContext(connection) as big:
        assert client.get(LIVE).json()["count"] == 5
    assert len(big.captured_queries) == len(small.captured_queries)


# --- servis: holat o'zgarishi ---


def test_mon_09_touch_reports_change_only_on_new_context_or_return() -> None:
    first = _approved()
    topic = Topic.objects.get(course=first.section.course, code="M01")
    sid = first.student.pk
    now = timezone.now()
    assert presence.touch(sid, kind="lab", topic_id=topic.pk, now=now)[1] is True
    assert (
        presence.touch(sid, kind="lab", topic_id=topic.pk, now=now + timedelta(seconds=15))[1]
        is False
    )
    later = now + timedelta(seconds=30)
    assert presence.touch(sid, kind="lab", topic_id=topic.pk, step="s1", now=later)[1] is True
    # step=None — joriy qadam saqlanadi (laboratoriya heartbeat'i qadamsiz keladi)
    row, changed = presence.touch(sid, kind="lab", topic_id=topic.pk, now=later)
    assert (row.step, changed) == ("s1", False)
    # oflayndan qaytish — o'zgarish
    back = later + presence.ONLINE_WINDOW + timedelta(seconds=1)
    assert presence.touch(sid, kind="lab", topic_id=topic.pk, now=back)[1] is True


def test_mon_09_is_online_boundary() -> None:
    now = timezone.now()
    assert presence.is_online(now - presence.ONLINE_WINDOW, now) is True
    assert (
        presence.is_online(now - presence.ONLINE_WINDOW - timedelta(microseconds=1), now) is False
    )
    assert presence.is_online(None, now) is False


def test_mon_09_redis_down_does_not_break_heartbeat() -> None:
    first = _approved()
    with mock.patch("apps.sections.realtime._send", side_effect=ConnectionError("redis")):
        assert _beat(_client(first.student), kind="other").status_code == 204
    assert StudentPresence.objects.filter(student=first.student).exists()


# --- WS: presence.changed (MON-06: ≤ 5 s) ---


@pytest.mark.django_db(transaction=True)
def test_mon_09_presence_change_reaches_own_monitor_within_5_seconds() -> None:
    first = _approved()
    other = _approved()

    async def scenario() -> tuple[Any, float]:
        ws = _Ws(first.section.instructor, first.section_id)
        assert (await ws.connect())["type"] == "websocket.accept"
        await sync_to_async(_beat)(_client(other.student), kind="other")  # boshqa guruh
        started = time.monotonic()
        response = await sync_to_async(_beat)(
            _client(first.student), kind="lecture", topic="M01", step="4"
        )
        assert response.status_code == 204
        message = await ws.receive(timeout=5)
        elapsed = time.monotonic() - started
        await ws.disconnect()
        return message, elapsed

    message, elapsed = async_to_sync(scenario)()
    assert elapsed < 5
    assert message["type"] == "presence.changed"
    entry = message["presence"]
    assert entry["student"]["id"] == first.student.pk
    assert entry["online"] is True
    assert entry["activity"] == {"kind": "lecture", "topic": "M01", "step": "4", "path": ""}
