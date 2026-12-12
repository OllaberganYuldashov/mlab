"""MON-02 (#565, #540 F15): plitkadagi "oxirgi xato" — hozirgi holat.

Muvaffaqiyatli ishga tushirish (`ok: true`) eski xatoni tozalaydi; xato sanagichi qadamga
bog'liq bo'lib qoladi (sariq rang takroriy xatolar uchun saqlanadi).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from apps.courses.models import Topic
from apps.monitoring import service
from apps.monitoring.models import LiveStatus
from apps.sections.models import Membership
from tests.accounts.factories import make_user
from tests.sections.factories import make_membership, make_section

NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)


@pytest.fixture
def member(db: None) -> tuple[Membership, Topic]:
    membership = make_membership(section=make_section(), student=make_user())
    topic, _ = Topic.objects.get_or_create(
        course=membership.section.course, code="M01", defaults={"title": "T", "order": 1}
    )
    return membership, topic


def _record(member: tuple[Membership, Topic], at: datetime, **kwargs: object) -> LiveStatus:
    membership, topic = member
    return service.record(
        membership.student_id,
        membership.section_id,
        topic.pk,
        now=at,
        **kwargs,  # type: ignore[arg-type]
    )


def test_mon_02_565_successful_run_clears_last_error(member: tuple[Membership, Topic]) -> None:
    _record(member, NOW, step="s1", error="NameError: x")
    _record(member, NOW + timedelta(seconds=5), error="NameError: x")
    status = _record(member, NOW + timedelta(seconds=10), ok=True)
    assert status.last_error == ""
    assert status.errors_on_step == 2  # takroriy xatolar sanog'i qadamda qoladi
    status.refresh_from_db()
    assert status.last_error == ""


def test_mon_02_565_heartbeat_keeps_last_error(member: tuple[Membership, Topic]) -> None:
    _record(member, NOW, error="ValueError: y")
    status = _record(member, NOW + timedelta(seconds=15))
    assert status.last_error == "ValueError: y"


def test_mon_02_565_error_wins_over_ok_in_same_payload(member: tuple[Membership, Topic]) -> None:
    status = _record(member, NOW, ok=True, error="ZeroDivisionError")
    assert status.last_error == "ZeroDivisionError"


@pytest.mark.django_db
def test_mon_02_565_activity_endpoint_ok_clears_error_tile() -> None:
    from django.core.cache import cache

    from tests.labs.test_lab_05_autosave import _approved, _client

    cache.clear()
    membership = _approved()
    client = _client(membership.student)
    url = "/api/labs/M01/activity"
    assert client.post(url, {"error": "NameError: x"}, format="json").status_code == 204
    assert LiveStatus.objects.get().last_error == "NameError: x"
    assert client.post(url, {"ok": True}, format="json").status_code == 204
    assert LiveStatus.objects.get().last_error == ""
    assert client.post(url, {"ok": "yo'q"}, format="json").status_code == 400
