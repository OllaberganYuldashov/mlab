"""AI-05, AI-06, AI-07 (#632): tutor servisi HTTP'siz — har xato turida kvota va qulf holati.

`apps.tutor.service` tayyorlash → chaqirish → yakunlash bosqichlarini view'siz bajaradi. Har holatda
tekshiriladi: talaba kvotasi (`TutorQuota.used`) qaytdimi, inflight qulf bo'shadimi, javob kodi va
`TutorRequest` natijasi. Provayder — `fake` (AI-04: tashqi chaqiruv yo'q).
"""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Iterator

import pytest
from asgiref.sync import async_to_sync
from django.core.cache import cache

from apps.accounts.models import User
from apps.courses.models import AiMode, Topic
from apps.sections.models import AccessWindow, Membership
from apps.tutor import quota, service
from apps.tutor.models import TutorOutcome, TutorQuota, TutorRequest
from apps.tutor.providers import AiUnavailable, TutorPrompt, fake, model_reply
from tests.labs.test_lab_05_autosave import _approved

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.calls.clear()
    fake.responses.clear()
    yield
    fake.responses.clear()
    cache.clear()


def _parts(lab: Membership) -> tuple[User, object, Topic]:
    return lab.student, lab.section, Topic.objects.get(course=lab.section.course, code="M01")


def _prepare(lab: Membership, question: str = "Gradient nima?") -> service.Prepared:
    student, section, topic = _parts(lab)
    prepared = service.prepare(student, section, topic, question, "")  # type: ignore[arg-type]
    assert isinstance(prepared, service.Prepared), prepared
    return prepared


def _used(student: User) -> int:
    return TutorQuota.objects.get(student=student).used


def _locked(student: User) -> bool:
    return cache.get(f"{quota.INFLIGHT_KEY_PREFIX}:{student.pk}") is not None


# --- tayyorlash ----------------------------------------------------------------------------


def test_ai_05_prepare_takes_quota_and_lock_and_redacts_prompt() -> None:
    lab = _approved()
    name = lab.student.full_name
    prepared = _prepare(lab, question=f"Men {name}, gradient nima?")

    assert _used(lab.student) == 1
    assert _locked(lab.student)
    assert prepared.ctx.mode != AiMode.OFF
    # AI-04: provayderga ketadigan prompt'da talaba ismi yo'q; ichki log uchun asl savol saqlanadi.
    assert name not in prepared.prompt.question
    assert name in prepared.ctx.question


def test_ai_05_prepare_disabled_section_takes_nothing() -> None:
    lab = _approved(ai_enabled=False)
    student, section, topic = _parts(lab)

    outcome = service.prepare(student, section, topic, "Savol", "")  # type: ignore[arg-type]

    assert outcome == service.Outcome(403, {"code": "ai_disabled", "detail": service.AI_DISABLED})
    assert not TutorQuota.objects.exists()
    assert not _locked(student)


def test_ai_05_prepare_proctored_window_denies() -> None:
    lab = _approved()
    AccessWindow.objects.filter(section=lab.section).update(proctored=True)
    student, section, topic = _parts(lab)

    outcome = service.prepare(student, section, topic, "Savol", "")  # type: ignore[arg-type]

    assert isinstance(outcome, service.Outcome)
    assert (outcome.status, outcome.body["code"]) == (403, "ai_proctored")
    assert not _locked(student)


def test_ai_05_prepare_busy_when_lock_held() -> None:
    lab = _approved()
    _prepare(lab)
    student, section, topic = _parts(lab)

    outcome = service.prepare(student, section, topic, "Yana", "")  # type: ignore[arg-type]

    assert outcome == service.Outcome(429, {"code": "ai_busy", "detail": service.AI_BUSY})
    assert _used(student) == 1  # ikkinchi urinish kvotani olmadi


def test_ai_05_prepare_exhausted_releases_lock(settings: object) -> None:
    settings.AI_DAILY_LIMIT_PER_STUDENT = 1  # type: ignore[attr-defined]
    lab = _approved()
    first = _prepare(lab)
    quota.release_inflight(lab.student.pk, first.lock_token)
    student, section, topic = _parts(lab)

    outcome = service.prepare(student, section, topic, "Yana", "")  # type: ignore[arg-type]

    assert isinstance(outcome, service.Outcome)
    assert (outcome.status, outcome.body["code"]) == (429, "ai_daily_limit")
    assert not _locked(student)


def test_ai_05_prepare_unexpected_quota_error_releases_lock(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lab = _approved()

    def _boom(student_id: int) -> quota.Ticket:
        raise RuntimeError("db down")

    monkeypatch.setattr(quota, "check", _boom)
    student, section, topic = _parts(lab)

    with pytest.raises(RuntimeError):
        service.prepare(student, section, topic, "Savol", "")  # type: ignore[arg-type]
    assert not _locked(student)


# --- sinxron yakunlash: har xato turi ------------------------------------------------------


def test_ai_05_answer_ok_keeps_quota_releases_lock() -> None:
    lab = _approved()
    fake.responses.append("Gradient — hosila.")
    prepared = _prepare(lab)

    outcome = service.answer_sync(prepared)

    assert outcome.status == 200
    assert outcome.body == {
        "answer": "Gradient — hosila.",
        "help_level": 3,
        "remaining": prepared.ticket.remaining,
        **prepared.ticket.hearts.payload(),
    }
    assert _used(lab.student) == 1
    assert not _locked(lab.student)
    assert TutorRequest.objects.get().outcome == TutorOutcome.OK


@pytest.mark.parametrize(
    ("reason", "used_after"),
    [("timeout", 0), ("unavailable", 0), ("rate_limited", 1), ("upstream", 1), ("bad_response", 1)],
)
def test_ai_05_answer_unavailable_refunds_only_transient(reason: str, used_after: int) -> None:
    lab = _approved()
    fake.responses.append(AiUnavailable(reason))
    prepared = _prepare(lab)

    outcome = service.answer_sync(prepared)

    assert outcome == service.Outcome(
        503, {"code": "ai_unavailable", "detail": service.AI_UNAVAILABLE}
    )
    assert _used(lab.student) == used_after
    assert not _locked(lab.student)
    assert TutorRequest.objects.get().outcome == TutorOutcome.UNAVAILABLE


def test_ai_05_answer_unexpected_error_refunds_and_hides_detail() -> None:
    lab = _approved()
    fake.responses.append(RuntimeError("internal secret"))
    prepared = _prepare(lab)

    outcome = service.answer_sync(prepared)

    assert outcome == service.Outcome(500, {"code": "ai_error", "detail": service.AI_UNAVAILABLE})
    assert _used(lab.student) == 0
    assert not _locked(lab.student)
    assert not TutorRequest.objects.exists()


def test_ai_05_answer_save_failure_after_ok_refunds(monkeypatch: pytest.MonkeyPatch) -> None:
    lab = _approved()
    fake.responses.append("Javob")
    prepared = _prepare(lab)

    def _boom(*args: object, **kwargs: object) -> None:
        raise RuntimeError("db write failed")

    monkeypatch.setattr(service, "_save", _boom)

    outcome = service.answer_sync(prepared)

    assert (outcome.status, outcome.body["code"]) == (500, "ai_error")
    assert _used(lab.student) == 0
    assert not _locked(lab.student)


def test_ai_05_unavailable_record_failure_still_answers(monkeypatch: pytest.MonkeyPatch) -> None:
    """Jurnal yozuvi yiqilsa ham talaba 503 oladi va qulf bo'shaydi."""
    lab = _approved()
    fake.responses.append(AiUnavailable("unavailable"))
    prepared = _prepare(lab)

    def _boom(*args: object, **kwargs: object) -> None:
        raise RuntimeError("db write failed")

    monkeypatch.setattr(service, "_save", _boom)

    outcome = service.answer_sync(prepared)

    assert outcome.status == 503
    assert _used(lab.student) == 0
    assert not _locked(lab.student)


# --- async yo'l: timeout va uzilish ----------------------------------------------------------


class _GatedProvider:
    def __init__(self) -> None:
        self.gate = threading.Event()
        self.started = threading.Event()

    def answer(self, prompt: TutorPrompt) -> str:
        del prompt
        self.started.set()
        self.gate.wait(timeout=10)
        return model_reply("kech javob")


def _record_refunds(monkeypatch: pytest.MonkeyPatch) -> list[quota.Ticket]:
    """Pool thread'idagi qaytarish boshqa DB ulanishida — test tranzaksiyasini ko'rmaydi."""
    refunded: list[quota.Ticket] = []
    monkeypatch.setattr(quota, "release", refunded.append)
    return refunded


def _wait_released(student: User) -> None:
    for _ in range(100):
        if not _locked(student):
            return
        threading.Event().wait(0.05)
    raise AssertionError("qulf 5 s ichida bo'shamadi")


def test_ai_07_async_ok_path() -> None:
    lab = _approved()
    fake.responses.append("Async javob")
    prepared = _prepare(lab)

    outcome = async_to_sync(service.answer_async)(prepared)

    assert outcome.status == 200
    assert outcome.body["answer"] == "Async javob"
    assert not _locked(lab.student)


def test_ai_07_async_timeout_defers_refund_and_unlock(monkeypatch: pytest.MonkeyPatch) -> None:
    lab = _approved()
    provider = _GatedProvider()
    monkeypatch.setattr(service, "get_provider", lambda: provider)
    monkeypatch.setattr(service, "TOTAL_TIMEOUT", -0.9)  # wait_for 0.1 s
    refunded = _record_refunds(monkeypatch)
    prepared = _prepare(lab)

    outcome = async_to_sync(service.answer_async)(prepared)

    assert (outcome.status, outcome.body["code"]) == (503, "ai_unavailable")
    # Provayder hali ishlayapti (pulli): qulf va kvota saqlanadi.
    assert _locked(lab.student)
    assert refunded == []
    provider.gate.set()
    _wait_released(lab.student)
    service._TUTOR_POOL.submit(lambda: None).result(timeout=5)
    assert refunded == [prepared.ticket]
    assert TutorRequest.objects.get().outcome == TutorOutcome.UNAVAILABLE


def test_ai_07_async_cancel_keeps_quota_unlocks_after_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lab = _approved()
    provider = _GatedProvider()
    monkeypatch.setattr(service, "get_provider", lambda: provider)
    refunded = _record_refunds(monkeypatch)
    prepared = _prepare(lab)

    async def scenario() -> None:
        task = asyncio.ensure_future(service.answer_async(prepared))
        while not provider.started.is_set():
            await asyncio.sleep(0.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    async_to_sync(scenario)()
    assert _locked(lab.student)  # provayder hali ishlayapti
    provider.gate.set()
    _wait_released(lab.student)
    service._TUTOR_POOL.submit(lambda: None).result(timeout=5)
    assert refunded == []  # uzilish kvotani qaytarmaydi (#448)
