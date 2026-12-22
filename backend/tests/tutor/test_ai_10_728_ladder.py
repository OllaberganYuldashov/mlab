"""AI-10 (#728): yordam darajasi — shartlar, rejim chegarasi, keyingi daraja."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.courses.models import AiMode
from apps.tutor import ladder
from apps.tutor.ladder import UNLOCK, help_level

NOW = timezone.now()
SECOND = timedelta(seconds=1)


@pytest.mark.parametrize("level", sorted(UNLOCK))
def test_ai_10_level_opens_by_errors_or_by_time(level: int) -> None:
    fails, wait = UNLOCK[level]
    assert help_level(AiMode.FULL, fails, NOW, NOW).level == level
    assert help_level(AiMode.FULL, fails - 1, NOW, NOW).level == level - 1
    assert help_level(AiMode.FULL, 0, NOW - wait, NOW).level == level
    assert help_level(AiMode.FULL, 0, NOW - wait + SECOND, NOW).level == level - 1


@pytest.mark.parametrize(
    ("mode", "cap"), [(AiMode.GUIDE, 2), (AiMode.EXPLAIN, 3), (AiMode.FULL, 4)]
)
def test_ai_10_mode_caps_level(mode: AiMode, cap: int) -> None:
    top = help_level(mode, 1_000, NOW - timedelta(days=1), NOW)
    assert (top.level, top.next_level) == (cap, None)
    assert top.payload() == {"level": cap, "next": None}
    assert ladder.without_lab(mode).level == cap


def test_ai_10_next_level_tells_time_and_errors_left() -> None:
    since = NOW - timedelta(minutes=1)
    state = help_level(AiMode.FULL, UNLOCK[2][0], since, NOW)
    assert (state.level, state.next_level) == (2, 3)
    assert state.next_at == since + UNLOCK[3][1]
    assert state.errors_left == UNLOCK[3][0] - UNLOCK[2][0]


def test_ai_10_step_not_started_is_first_level_without_time() -> None:
    state = help_level(AiMode.FULL, 0, None, NOW)
    assert (state.level, state.next_level, state.next_at) == (1, 2, None)
