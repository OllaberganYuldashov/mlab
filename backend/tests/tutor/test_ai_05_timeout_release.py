"""AI-05, AI-07 (#493): tutor timeout'ida qulf va kvota provayder chaqiruvi tugagach qaytadi.

Avval: 21 s kutish tugaganda kvota va qulf darhol qaytarilardi, provayder esa thread-pool'da
hali ishlardi — talaba ikkinchi pulli so'rovni boshlay olardi (bir vaqtda ~2 ta).
Provayder — sekin soxta (fake) klass.
"""

from __future__ import annotations

import threading
from collections.abc import Iterator
from typing import Any

import pytest
from django.core.cache import cache
from django.test import override_settings

from apps.tutor import quota, service
from apps.tutor.models import TutorOutcome, TutorRequest
from apps.tutor.providers import TutorPrompt, model_reply
from tests.labs.test_lab_05_autosave import _approved, _client

pytestmark = pytest.mark.django_db

URL = "/api/labs/M01/tutor"


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


class _GatedProvider:
    """Javob `gate` ochilguncha qaytmaydi (timeout'dan keyin ham ishlayotgan provayder)."""

    def __init__(self) -> None:
        self.gate = threading.Event()
        self.started = threading.Event()

    def answer(self, prompt: TutorPrompt) -> str:
        del prompt
        self.started.set()
        self.gate.wait(timeout=10)
        return model_reply("kech javob")


def _drain_pool() -> None:
    service._TUTOR_POOL.submit(lambda: None).result(timeout=5)


def _wait_for(event: threading.Event) -> None:
    """Pool'da bir nechta ishchi bor: bo'sh vazifa provayderdan oldin tugashi mumkin."""
    assert event.wait(timeout=5), "kechiktirilgan bo'shatish 5 s ichida bajarilmadi"


def test_ai_05_timeout_keeps_lock_and_quota_until_provider_finishes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lab = _approved()
    student = lab.student
    provider = _GatedProvider()
    monkeypatch.setattr(service, "get_provider", lambda: provider)
    monkeypatch.setattr(service, "TOTAL_TIMEOUT", -0.9)  # wait_for 0.1 s
    released: list[tuple[int, str]] = []
    refunded: list[quota.Ticket] = []
    unlocked = threading.Event()
    real_release_inflight = quota.release_inflight

    def _record_inflight(sid: int, tok: str) -> bool:
        released.append((sid, tok))
        try:
            return real_release_inflight(sid, tok)
        finally:
            unlocked.set()

    monkeypatch.setattr(quota, "release_inflight", _record_inflight)
    monkeypatch.setattr(quota, "release", lambda ticket: refunded.append(ticket))

    with override_settings(AI_TUTOR_RATE="100/min"):
        first = _client(student).post(URL, {"question": "Gradient nima?"}, format="json")
        assert first.status_code == 503
        assert first.json()["code"] == "ai_unavailable"
        assert provider.started.is_set()
        # Provayder hali ishlayapti: qulf saqlanadi, kvota qaytmagan — ikkinchi so'rov band.
        assert released == []
        assert refunded == []
        second = _client(student).post(URL, {"question": "Yana?"}, format="json")
        assert second.status_code == 429
        assert second.json()["code"] == "ai_busy"

        provider.gate.set()
        _wait_for(unlocked)
        _drain_pool()
        assert [sid for sid, _ in released] == [student.pk]
        assert len(refunded) == 1
        assert refunded[0].student_id == student.pk
        assert TutorRequest.objects.get().outcome == TutorOutcome.UNAVAILABLE


def test_ai_05_late_release_refund_failure_still_unlocks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Kvota qaytarish (DB) yiqilsa ham qulf bo'shaydi — talaba 60 s TTL ni kutmaydi."""
    released: list[tuple[int, str]] = []
    monkeypatch.setattr(quota, "release_inflight", lambda sid, tok: released.append((sid, tok)))

    def _boom(ticket: object) -> None:
        raise RuntimeError("db down")

    monkeypatch.setattr(quota, "release", _boom)
    ctx: Any = type("Ctx", (), {"student": type("S", (), {"pk": 9})()})()
    prepared: Any = type("P", (), {"ctx": ctx, "lock_token": "t9", "ticket": object()})()
    service._release_late(prepared, refund=True)
    assert released == [(9, "t9")]
