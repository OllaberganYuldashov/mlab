"""AI-12 (#725): "yuraklar" — to'lish formulasi, 0 da 429, qaytarish, parallel so'rovlar."""

from __future__ import annotations

import threading
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest
from django.core.cache import cache
from django.db import connection

from apps.accounts.models import User
from apps.tutor import hearts, quota
from apps.tutor.models import TutorBudget, TutorQuota
from apps.tutor.providers import AiUnavailable, fake
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client

pytestmark = pytest.mark.django_db

NOW = datetime(2026, 12, 22, 6, 0, tzinfo=UTC)
URL = "/api/labs/M01/tutor"


@pytest.fixture(autouse=True)
def _clean(settings: Any) -> Iterator[None]:
    settings.AI_TUTOR_RATE = "1000/min"
    cache.clear()
    fake.calls.clear()
    fake.responses.clear()
    yield
    fake.responses.clear()
    cache.clear()


def _set(student: User, tokens: str, at: datetime = NOW) -> None:
    TutorBudget.objects.update_or_create(
        student=student, defaults={"tokens": Decimal(tokens), "updated_at": at}
    )


def _ask(student: User) -> Any:
    return _client(student).post(URL, {"question": "Gradient nima?"}, format="json")


@pytest.mark.parametrize(
    ("tokens", "elapsed", "count", "next_in"),
    [
        ("0", 0, 0, 180),
        ("0", 179, 0, 1),
        ("0", 180, 1, 180),
        ("2.5", 90, 3, 180),
        ("4", 60, 4, 120),
        ("0", 1799, 9, 1),
        ("0", 1800, 10, None),
        ("9", 100_000, 10, None),  # sig'imdan oshmaydi
        ("3", -600, 3, 180),  # soat orqaga ketsa ham kamaymaydi
    ],
)
def test_ai_12_refill_formula(tokens: str, elapsed: int, count: int, next_in: int | None) -> None:
    student = make_user()
    _set(student, tokens)
    at = NOW + timedelta(seconds=elapsed)
    state = hearts.current(student.pk, at)
    assert state.count == count
    if next_in is None:
        assert state.next_at is None
    else:
        assert state.next_at is not None
        assert abs((state.next_at - at).total_seconds() - next_in) < 0.1


def test_ai_12_new_student_is_full_and_reading_writes_nothing() -> None:
    student = make_user()
    assert hearts.current(student.pk).count == hearts.CAPACITY
    assert not TutorBudget.objects.exists()


def test_ai_12_spend_until_empty_then_refill() -> None:
    student = make_user()
    left = [hearts.spend(student.pk, NOW) for _ in range(hearts.CAPACITY + 1)]
    assert [h.count if h else None for h in left] == [9, 8, 7, 6, 5, 4, 3, 2, 1, 0, None]
    assert hearts.spend(student.pk, NOW + timedelta(seconds=170)) is None
    later = hearts.spend(student.pk, NOW + timedelta(seconds=181))
    assert later is not None
    assert later.count == 0


def test_ai_12_failed_spend_does_not_reset_refill() -> None:
    """Bo'sh paytda qayta-qayta so'rash to'lishni kechiktirmaydi."""
    student = make_user()
    _set(student, "0")
    for seconds in range(10, 180, 10):
        assert hearts.spend(student.pk, NOW + timedelta(seconds=seconds)) is None
    assert hearts.spend(student.pk, NOW + timedelta(seconds=180)) is not None


def test_ai_12_refund_is_capped() -> None:
    student = make_user()
    hearts.refund(student.pk, NOW)  # yozuv yo'q — hech narsa bo'lmaydi
    _set(student, "4")
    hearts.refund(student.pk, NOW)
    assert hearts.current(student.pk, NOW).count == 5
    _set(student, "9.5")
    hearts.refund(student.pk, NOW)
    assert hearts.current(student.pk, NOW).tokens == hearts.CAPACITY


# --- API ---------------------------------------------------------------------------------------


def test_ai_12_answer_and_status_report_hearts() -> None:
    student = _approved().student
    status = _client(student).get(f"{URL}/status").json()
    assert (status["hearts"], status["hearts_max"], status["next_heart_at"]) == (10, 10, None)
    body = _ask(student).json()
    assert (body["hearts"], body["hearts_max"]) == (9, 10)
    assert body["next_heart_at"] is not None
    assert _client(student).get(f"{URL}/status").json()["hearts"] == 9


def test_ai_12_no_hearts_is_429_without_spending_anything() -> None:
    student = _approved().student
    _ask(student)
    _set(student, "0.4", datetime.now(UTC))
    calls = len(fake.calls)
    response = _ask(student)
    assert response.status_code == 429
    body = response.json()
    assert (body["code"], body["hearts"]) == ("ai_no_hearts", 0)
    assert body["next_heart_at"]
    assert len(fake.calls) == calls
    assert TutorQuota.objects.get(student=student).used == 1  # kunlik son ham olinmadi
    assert TutorQuota.objects.get(student=None).used == 1
    _set(student, "1", datetime.now(UTC))
    assert _ask(student).status_code == 200  # qulf bo'shagan


def test_ai_12_daily_and_total_limits_still_apply(settings: Any) -> None:
    student = _approved().student
    settings.AI_DAILY_LIMIT_PER_STUDENT = 1
    assert _ask(student).status_code == 200
    assert _ask(student).json()["code"] == "ai_daily_limit"
    assert hearts.current(student.pk).count == 9  # rad etilgan savol yurak olmaydi
    settings.AI_DAILY_LIMIT_PER_STUDENT = 30
    settings.AI_DAILY_LIMIT_TOTAL = 1
    assert _ask(student).json()["code"] == "ai_total_limit"
    assert hearts.current(student.pk).count == 9


def test_ai_12_heart_returns_only_with_quota() -> None:
    student = _approved().student
    fake.responses.append(AiUnavailable("timeout"))
    assert _ask(student).status_code == 503
    assert hearts.current(student.pk).count == 10
    fake.responses.append(AiUnavailable("bad_response"))  # #552: kvota ham qaytmaydi
    assert _ask(student).status_code == 503
    assert hearts.current(student.pk).count == 9


def test_ai_12_students_do_not_share_hearts() -> None:
    first, second = _approved().student, _approved().student
    _set(first, "0", datetime.now(UTC))
    assert _ask(first).status_code == 429
    assert _ask(second).json()["hearts"] == 9


# --- parallel ------------------------------------------------------------------------------------


@pytest.mark.django_db(transaction=True)
def test_ai_12_parallel_requests_never_overspend() -> None:
    student = make_user()
    _set(student, "3")
    barrier = threading.Barrier(8)
    results: list[str] = []

    def take() -> None:
        try:
            barrier.wait()
            quota.check(student.pk, NOW)
            results.append("ok")
        except quota.Exhausted as exc:
            results.append(exc.scope)
        finally:
            connection.close()

    threads = [threading.Thread(target=take) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(results) == ["hearts"] * 5 + ["ok"] * 3
    assert TutorBudget.objects.get().tokens == 0
    assert TutorQuota.objects.get(student=student).used == 3
