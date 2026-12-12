"""MON-01, MON-02, MON-06 (I4-01): talabaning joriy holati va plitka rangi qoidalari."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from django.db import IntegrityError, transaction

from apps.courses.models import Topic
from apps.monitoring import service
from apps.monitoring.colors import (
    ACTIVE_WINDOW,
    REPEATED_ERRORS,
    STUCK_RED,
    STUCK_YELLOW,
    TileColor,
    tile_color,
)
from apps.monitoring.models import ERROR_MAX_LENGTH, LiveStatus
from apps.sections.models import Membership
from tests.accounts.factories import make_user
from tests.sections.factories import make_membership, make_section

NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)


def _status(
    *,
    seen: timedelta | None = timedelta(seconds=10),
    step: str = "s1",
    on_step: timedelta = timedelta(minutes=1),
    errors: int = 0,
    help_ago: timedelta | None = None,
) -> LiveStatus:
    return LiveStatus(
        step=step,
        step_since=NOW - on_step if step else None,
        errors_on_step=errors,
        last_seen=NOW - seen if seen is not None else None,
        help_requested_at=NOW - help_ago if help_ago is not None else None,
    )


@pytest.mark.parametrize(
    ("status", "submitted", "expected"),
    [
        (None, False, TileColor.GRAY),  # laboratoriyani hali ochmagan
        (_status(seen=None), False, TileColor.GRAY),
        (_status(seen=ACTIVE_WINDOW + timedelta(seconds=1)), False, TileColor.GRAY),
        (_status(seen=ACTIVE_WINDOW), False, TileColor.BLUE),  # chegara — hali faol
        (_status(), False, TileColor.BLUE),
        (_status(step=""), False, TileColor.BLUE),  # qadam hali tanlanmagan
        (_status(on_step=STUCK_YELLOW), False, TileColor.BLUE),
        (_status(on_step=STUCK_YELLOW + timedelta(seconds=1)), False, TileColor.YELLOW),
        (_status(errors=REPEATED_ERRORS - 1), False, TileColor.BLUE),
        (_status(errors=REPEATED_ERRORS), False, TileColor.YELLOW),
        (_status(on_step=STUCK_RED), False, TileColor.YELLOW),
        (_status(on_step=STUCK_RED + timedelta(seconds=1)), False, TileColor.RED),
        (_status(help_ago=timedelta(minutes=3)), False, TileColor.RED),
        # Yordam so'rovi faol bo'lmagan talabada ham ko'rinib turadi.
        (_status(seen=timedelta(hours=1), help_ago=timedelta(hours=1)), False, TileColor.RED),
        # Topshirgan — yashil, boshqa belgilardan ustun.
        (_status(help_ago=timedelta(minutes=1), errors=9), True, TileColor.GREEN),
        (None, True, TileColor.GREEN),
    ],
)
def test_mon_01_tile_color_rules(
    status: LiveStatus | None, submitted: bool, expected: TileColor
) -> None:
    assert tile_color(status, submitted=submitted, now=NOW) == expected


def test_mon_01_thresholds_match_srs() -> None:
    # SRS MON-01: sariq — 5 daqiqadan ortiq, qizil — 10 daqiqadan ortiq.
    assert timedelta(minutes=5) == STUCK_YELLOW
    assert timedelta(minutes=10) == STUCK_RED
    assert ACTIVE_WINDOW < STUCK_YELLOW


@pytest.fixture
def member(db: None) -> tuple[Membership, Topic]:
    membership = make_membership(section=make_section(), student=make_user())
    topic, _ = Topic.objects.get_or_create(
        course=membership.section.course, code="M01", defaults={"title": "T", "order": 1}
    )
    return membership, topic


def _record(member: tuple[Membership, Topic], at: datetime, **kwargs: Any) -> LiveStatus:
    membership, topic = member
    return service.record(membership.student_id, membership.section_id, topic.pk, now=at, **kwargs)


def test_mon_06_heartbeat_creates_then_only_touches_last_seen(
    member: tuple[Membership, Topic],
) -> None:
    first = _record(member, NOW)
    assert (first.last_seen, first.step, first.step_since) == (NOW, "", None)
    later = _record(member, NOW + timedelta(seconds=15))
    assert later.pk == first.pk
    assert later.last_seen == NOW + timedelta(seconds=15)
    assert LiveStatus.objects.count() == 1


def test_mon_02_step_change_resets_timer_and_error_count(
    member: tuple[Membership, Topic],
) -> None:
    _record(member, NOW, step="s1")
    _record(member, NOW + timedelta(minutes=1), error="NameError: x")
    _record(member, NOW + timedelta(minutes=2), error="NameError: x")
    same = _record(member, NOW + timedelta(minutes=3), step="s1")
    assert (same.step_since, same.errors_on_step) == (NOW, 2)  # o'sha qadam — taymer davom etadi

    moved = _record(member, NOW + timedelta(minutes=4), step="s2")
    assert (moved.step, moved.step_since, moved.errors_on_step) == (
        "s2",
        NOW + timedelta(minutes=4),
        0,
    )
    assert moved.last_error == "NameError: x"  # MON-02: oxirgi xato ko'rinib turadi


def test_mon_02_error_with_step_counts_on_new_step(member: tuple[Membership, Topic]) -> None:
    _record(member, NOW, step="s1", error="a")
    status = _record(member, NOW + timedelta(minutes=1), step="s2", error="b")
    assert (status.step, status.errors_on_step, status.last_error) == ("s2", 1, "b")


def test_mon_02_long_error_is_truncated(member: tuple[Membership, Topic]) -> None:
    status = _record(member, NOW, error="oʻ" * ERROR_MAX_LENGTH)
    assert len(status.last_error) == ERROR_MAX_LENGTH
    status.refresh_from_db()
    assert len(status.last_error) == ERROR_MAX_LENGTH


def test_mon_01_step_and_timer_go_together(member: tuple[Membership, Topic]) -> None:
    membership, topic = member
    with pytest.raises(IntegrityError), transaction.atomic():
        LiveStatus.objects.create(
            student_id=membership.student_id,
            section_id=membership.section_id,
            topic=topic,
            step="s1",
            step_since=None,
        )


def test_mon_01_one_row_per_student_section_topic(member: tuple[Membership, Topic]) -> None:
    membership, topic = member
    _record(member, NOW)
    with pytest.raises(IntegrityError), transaction.atomic():
        LiveStatus.objects.create(
            student_id=membership.student_id, section_id=membership.section_id, topic=topic
        )


def test_mon_02_error_counter_is_capped(member: tuple[Membership, Topic]) -> None:
    membership, topic = member
    LiveStatus.objects.create(
        student_id=membership.student_id,
        section_id=membership.section_id,
        topic=topic,
        errors_on_step=service.ERRORS_CAP,
    )
    assert _record(member, NOW, error="x").errors_on_step == service.ERRORS_CAP
