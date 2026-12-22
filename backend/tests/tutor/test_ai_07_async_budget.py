"""AI-07, NFR-01 (#448): Tutor provayderi <= 20 s timeout byudjeti va ASGI parallel yuklama."""

from __future__ import annotations

import asyncio
import json
import time
import urllib.error
from collections.abc import Iterator
from datetime import timedelta
from email.message import Message
from typing import Any

import pytest
from asgiref.sync import async_to_sync
from django.core.cache import cache
from django.db import connections
from django.test import AsyncClient, override_settings
from django.utils import timezone

from apps.courses.models import Topic
from apps.sections.models import AccessWindow, WindowMode
from apps.tutor import providers, quota, service
from apps.tutor.models import TutorRequest
from apps.tutor.providers import AiUnavailable, GeminiProvider, TutorPrompt, model_reply
from tests.accounts.factories import make_user
from tests.sections.factories import decide_membership, make_course, make_membership, make_section

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _prompt() -> TutorPrompt:
    return TutorPrompt(system="sys", question="q?", code="", topic="M01. Kirish")


def test_ai_07_gemini_budget_clamps_timeout_and_skips_late_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert providers.TOTAL_TIMEOUT <= 20.0
    provider = GeminiProvider(api_key="test-key", model="gemini-2.5-flash")

    now = [0.0]
    sleeps: list[float] = []
    timeouts: list[float] = []

    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    monkeypatch.setattr(time, "sleep", sleeps.append)

    def slow_fail(req: Any, timeout: float = 0.0) -> Any:
        timeouts.append(timeout)
        now[0] += 19.3
        raise urllib.error.URLError("slow")

    monkeypatch.setattr(providers._OPENER, "open", slow_fail)
    with pytest.raises(AiUnavailable, match="unavailable"):
        provider.answer(_prompt())
    assert len(timeouts) == 1
    assert timeouts[0] <= providers.TOTAL_TIMEOUT
    assert sleeps == []  # qolgan byudjet <= MIN_ATTEMPT_TIMEOUT -> qayta urinish o'tkazib yuborildi


def test_ai_07_gemini_second_attempt_receives_remaining_budget_and_no_429_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = GeminiProvider(api_key="test-key", model="gemini-2.5-flash")
    now = [0.0]
    sleeps: list[float] = []
    timeouts: list[float] = []

    def _fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)
        now[0] += seconds

    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    monkeypatch.setattr(time, "sleep", _fake_sleep)

    class _OkResp:
        def __enter__(self) -> _OkResp:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self, n: int = -1) -> bytes:
            del n
            return json.dumps(
                {"candidates": [{"content": {"parts": [{"text": "Javob"}]}}]}
            ).encode()

    calls = 0

    def fail_then_ok(req: Any, timeout: float = 0.0) -> Any:
        nonlocal calls
        timeouts.append(timeout)
        calls += 1
        if calls == 1:
            now[0] += 10.0
            raise urllib.error.URLError("transient")
        return _OkResp()

    monkeypatch.setattr(providers._OPENER, "open", fail_then_ok)
    assert provider.answer(_prompt()) == "Javob"
    assert len(timeouts) == 2
    assert timeouts[1] <= 10.0 - sleeps[0] + 1e-6

    # 429 qayta urinilmaydi
    timeouts.clear()

    def rate_limited(req: Any, timeout: float = 0.0) -> Any:
        timeouts.append(timeout)
        raise urllib.error.HTTPError("https://example.com", 429, "Too Many", Message(), None)

    monkeypatch.setattr(providers._OPENER, "open", rate_limited)
    with pytest.raises(AiUnavailable, match="rate_limited"):
        provider.answer(_prompt())
    assert len(timeouts) == 1


@pytest.mark.django_db(transaction=True)
def test_ai_07_40_parallel_tutor_requests_do_not_block_healthz_or_lab_api(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    course = make_course()
    topic = Topic.objects.create(course=course, code="M01", title="Kirish", order=1)
    section = make_section(course=course)
    AccessWindow.objects.create(
        section=section,
        topic=topic,
        mode=WindowMode.OPEN_NOW,
        opens_at=timezone.now() - timedelta(minutes=1),
    )

    students = []
    for _ in range(40):
        m = decide_membership(make_membership(section=section, student=make_user()))
        students.append(m.student)

    tutor_clients: list[AsyncClient] = []
    for s in students:
        c = AsyncClient()
        c.force_login(s)
        tutor_clients.append(c)

    probe_client = AsyncClient()
    probe_client.force_login(students[0])

    class _SlowProvider:
        def answer(self, prompt: TutorPrompt) -> str:
            del prompt
            time.sleep(5.0)
            return model_reply("Parallel javob")

    monkeypatch.setattr(service, "get_provider", lambda: _SlowProvider())

    async def scenario() -> tuple[
        list[int], list[tuple[int, float]], list[tuple[int, float]], float
    ]:
        async def ask(c: AsyncClient) -> int:
            resp: Any = await c.post(
                "/api/labs/M01/tutor",
                data=json.dumps({"question": "Regressiya nima?"}),
                content_type="application/json",
            )
            return int(resp.status_code)

        async def probe_loop() -> tuple[list[tuple[int, float]], list[tuple[int, float]]]:
            health_samples: list[tuple[int, float]] = []
            lab_samples: list[tuple[int, float]] = []
            # 5 s kutish oynasi ichida /healthz va lab API javob tezligini o'lchaymiz
            await asyncio.sleep(0.3)
            for _ in range(10):
                t0 = time.perf_counter()
                rh: Any = await probe_client.get("/healthz")
                health_samples.append((int(rh.status_code), time.perf_counter() - t0))

                t1 = time.perf_counter()
                rl: Any = await probe_client.get("/api/labs/M01/work")
                lab_samples.append((int(rl.status_code), time.perf_counter() - t1))
                await asyncio.sleep(0.25)
            return health_samples, lab_samples

        started = time.perf_counter()
        tutor_statuses, (health_samples, lab_samples) = await asyncio.gather(
            asyncio.gather(*(ask(c) for c in tutor_clients)),
            probe_loop(),
        )
        total_elapsed = time.perf_counter() - started
        return tutor_statuses, health_samples, lab_samples, total_elapsed

    with override_settings(AI_DAILY_LIMIT_TOTAL=1000, AI_TUTOR_RATE="100/min"):
        tutor_statuses, health_samples, lab_samples, total_elapsed = async_to_sync(scenario)()

    connections.close_all()

    assert all(code == 200 for code in tutor_statuses), tutor_statuses
    assert total_elapsed < 12.0, f"Sequential bottleneck detected: {total_elapsed:.2f}s"

    health_latencies = sorted(lat for _, lat in health_samples)
    lab_latencies = sorted(lat for _, lat in lab_samples)
    assert all(code == 200 for code, _ in health_samples)
    assert all(code == 200 for code, _ in lab_samples)
    assert health_latencies[8] < 0.5, f"/healthz p90={health_latencies[8]:.3f}s"
    assert lab_latencies[8] < 0.5, f"lab API p90={lab_latencies[8]:.3f}s"
    assert TutorRequest.objects.count() == 40


def test_ai_07_client_disconnect_keeps_quota_and_lock_until_provider_finishes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Uzilish kvotani qaytarmaydi; qulf provayder chaqiruvi tugaganda bo'shaydi (#448)."""
    released: list[tuple[int, str]] = []
    refunded: list[object] = []
    monkeypatch.setattr(quota, "release_inflight", lambda sid, tok: released.append((sid, tok)))
    monkeypatch.setattr(quota, "release", lambda ticket: refunded.append(ticket))
    ctx: Any = type("Ctx", (), {"student": type("S", (), {"pk": 7})()})()
    prepared: Any = type("P", (), {"ctx": ctx, "lock_token": "tok", "ticket": object()})()

    async def scenario() -> None:
        loop = asyncio.get_running_loop()
        future: asyncio.Future[str] = loop.create_future()
        service._release_when_done(future, prepared)
        await asyncio.sleep(0)
        assert released == []  # provayder hali ishlayapti — qulf saqlanadi
        future.set_result("javob")
        await asyncio.sleep(0)

    asyncio.run(scenario())
    service._TUTOR_POOL.submit(lambda: None).result(timeout=5)  # navbatdagi bo'shatish tugasin
    assert released == [(7, "tok")]
    assert refunded == []
