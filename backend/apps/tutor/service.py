"""Ustoz-AI savoli servisi (AI-05, AI-06, AI-07; #632): tayyorlash, chaqirish, yakunlash — HTTP'siz.

View (`views.TutorAskView`) faqat HTTP qatlami: kirish, ruxsat, validatsiya va javobni render.
Bu yerda: AI rejimi (`resolve_ai_mode`), topshiriq konteksti va yordam darajasi (AI-10 —
`context`, `ladder`), prompt (AI-04 — `privacy.redact`), inflight qulf va kunlik
kvota (`quota`), provayder chaqiruvi alohida pool'da (AI-07) va natijani yozish (AI-06).

Kvota va qulf qoidalari (har biri `test_ai_05_632_service.py` da):
- OK — kvota sarflanadi, qulf bo'shaydi.
- `AiUnavailable` — 503; kvota faqat vaqtinchalik sababda qaytadi (`refundable`, #552).
- Kutilmagan xato (provayder yoki yozish) — 500 `ai_error`, kvota qaytadi, tafsilot faqat logda.
- Timeout (async) — 503; kvota va qulf provayder chaqiruvi **tugagach** qaytadi (#493): u pulli va
  hali ishlayapti, shu orada ikkinchi so'rov boshlanmasin.
- Mijoz uzildi (async bekor qilindi) — kvota qaytmaydi (#448), qulf provayder tugagach bo'shaydi.
- Yurak (AI-12) kvota bilan bitta tranzaksiyada olinadi va u bilan birga qaytadi.
- Javob yechimga juda o'xshasa yoki yordam darajasidan oshsa (AI-11, AI-10, `guard.generate`) —
  qayta so'raladi yoki tayyor maslahat;
  talaba kvotasi oddiy javobdagi kabi 1 ta, ikkinchi chaqiruv platforma hisobiga yoziladi.
Qulf bo'shatish hamma yo'lda `finally` da — xato kvotani qaytarishda bo'lsa ham.
"""

from __future__ import annotations

import asyncio
import atexit
import logging
import math
import secrets
import time
from concurrent.futures import Future, ThreadPoolExecutor
from decimal import Decimal
from typing import Any, NamedTuple

from asgiref.sync import sync_to_async
from django.conf import settings
from django.db import close_old_connections
from django.utils import timezone
from rest_framework import status

from apps.accounts.models import User
from apps.courses.models import AiMode, Topic
from apps.grading.models import Assignment
from apps.monitoring import realtime
from apps.monitoring import service as monitoring
from apps.sections.models import AccessWindow, Section
from apps.sections.settings import effective_ai_mode
from apps.tutor import context, guard, ladder, prompts, quota
from apps.tutor.hearts import HEART_EVERY, Hearts
from apps.tutor.models import TutorOutcome, TutorRequest
from apps.tutor.privacy import redact, section_names
from apps.tutor.providers import TOTAL_TIMEOUT, AiUnavailable, TutorPrompt, get_provider

logger = logging.getLogger("mlab.tutor")

AI_DISABLED = "Bu guruhda AI yordamchi o'chirilgan."
AI_PROCTORED = "Nazorat rejimida AI yordamchi o'chirilgan."
AI_UNAVAILABLE = "AI yordamchi hozir javob bera olmadi. Birozdan keyin qayta urinib ko'ring."
AI_BUSY = "Oldingi savolingizga javob tayyorlanmoqda. Javobni kuting."
AI_DAILY_LIMIT = (
    "Bugungi AI savollar limiti tugadi ({limit} ta). Ertaga yana so'rashingiz mumkin — "
    "hozircha o'qituvchingizdan yordam so'rang."
)
AI_TOTAL_LIMIT = (
    "Bugun platformadagi AI savollarining umumiy limiti tugadi. Ertaga qayta urinib ko'ring — "
    "hozircha o'qituvchingizdan yordam so'rang."
)
# Bitta talaba bir vaqtda bitta so'rov: worker'lar parallel so'rovlar bilan band bo'lmasin.
# TTL - provayderning eng uzun kutishidan (20 s) katta; jarayon o'lsa qulf o'zi ketadi.
INFLIGHT_TTL = 60
AI_NO_HEARTS = (
    "Yuraklar tugadi. Keyingisi {minutes} daqiqa ichida to'ladi — shu orada savolingizni "
    "aniqlashtirib oling yoki maslahatlarni ko'ring."
)
# AI-07 (#448): AI provayderi uchun alohida threadpool - ASGI/Django threadpool'ni bloklamasin.
_TUTOR_WORKERS = 64
_TUTOR_POOL = ThreadPoolExecutor(max_workers=_TUTOR_WORKERS, thread_name_prefix="tutor-ai")
atexit.register(_TUTOR_POOL.shutdown, False)


class Outcome(NamedTuple):
    """HTTP'siz natija: view uni `Response(body, status)` ga aylantiradi."""

    status: int
    body: dict[str, Any]


class Context(NamedTuple):
    student: User
    section: Section
    topic: Topic
    mode: AiMode
    question: str  # asl savol — faqat ichki log (AI-06); provayderga `prompt.question` ketadi
    step_key: str = ""
    help: ladder.Help = ladder.Help(ladder.FIRST)


class Prepared(NamedTuple):
    """Qulf va kvota olingan so'rov: `finish` (yoki kechiktirilgan bo'shatish) ularni qaytaradi."""

    prompt: TutorPrompt
    ctx: Context
    lock_token: str
    ticket: quota.Ticket
    limits: guard.Limits
    guard: guard.Guard | None = None  # AI-11: `None` — mavzuda lab yoki yechim yo'q


def task_ai_mode(topic: Topic) -> AiMode:
    """AI-01 (#563): mavzu topshirig'ining default rejimi (bir mavzu — bir lab, #559).

    Mavzuda lab yo'q — `full` (faqat guruh chegarasi cheklaydi).
    """
    mode = (
        Assignment.objects.filter(course_id=topic.course_id, topic_code=topic.code)
        .values_list("ai_mode", flat=True)
        .first()
    )
    return AiMode(mode) if mode else AiMode.FULL


def resolve_ai_mode(
    section: Section, topic: Topic, task_mode: AiMode | str | None = None
) -> tuple[AiMode, str | None]:
    """AI-01, ACC-09: samarali AI rejimi va rad etish kodi (`ai_proctored` / `ai_disabled`).

    `task_mode` berilmasa — mavzu topshirig'idan (`task_ai_mode`);
    guruh chegarasi — `effective_ai_mode` da.
    """
    if AccessWindow.objects.filter(section=section, topic=topic, proctored=True).exists():
        return AiMode.OFF, "ai_proctored"
    mode = effective_ai_mode(section, task_ai_mode(topic) if task_mode is None else task_mode)
    if mode == AiMode.OFF:
        return AiMode.OFF, "ai_disabled"
    return mode, None


def prepare(
    student: User,
    section: Section,
    topic: Topic,
    question: str,
    code: str,
    *,
    step: str = "",
    check: str = "",
) -> Prepared | Outcome:
    """Rejim → kontekst → prompt → qulf → kvota.

    Rad etilsa `Outcome` (qulf olinmagan yoki bo'shatilgan).
    """
    mode, deny_code = resolve_ai_mode(section, topic)
    if mode == AiMode.OFF:
        detail = AI_PROCTORED if deny_code == "ai_proctored" else AI_DISABLED
        return Outcome(status.HTTP_403_FORBIDDEN, {"code": deny_code, "detail": detail})
    others = section_names(section)  # AI-04 (#495): o'qituvchi va kursdoshlar ismlari
    now = timezone.now()
    situation = context.situation(student, section, topic, mode, now, step)
    nonce = secrets.token_hex(6)
    prompt = TutorPrompt(
        system=prompts.build_system_prompt(mode, situation.help.level, nonce, situation.task),
        question=redact(question, student, others),
        code=redact(code, student, others),
        topic=redact(f"{topic.code}. {topic.title}", student, others),
        check=redact(check, student, others),
        history=context.history(student, topic, others, now),
        nonce=nonce,
    )
    lock_token = quota.acquire_inflight(student.pk, INFLIGHT_TTL)
    if lock_token is None:
        return Outcome(status.HTTP_429_TOO_MANY_REQUESTS, {"code": "ai_busy", "detail": AI_BUSY})
    try:
        checker = guard.build(student, topic, code)
        ticket = quota.check(student.pk)
    except quota.Exhausted as exc:
        quota.release_inflight(student.pk, lock_token)
        return limit_outcome(exc.scope, student.pk, exc.hearts)
    except BaseException:
        quota.release_inflight(student.pk, lock_token)
        raise
    step_key = situation.task.step_key if situation.task else ""
    ctx = Context(student, section, topic, mode, question, step_key, situation.help)
    limits = guard.limits(situation, code)
    return Prepared(prompt, ctx, lock_token, ticket, limits, checker)


def answer_sync(prepared: Prepared) -> Outcome:
    """Provayderni shu thread'da chaqirish (sinxron yo'l; HTTP async yo'ldan o'tadi)."""
    started = time.monotonic()
    try:
        reply = guard.generate(get_provider(), prepared.prompt, prepared.guard, prepared.limits)
    except Exception as exc:
        return finish(prepared, None, exc, started)
    return finish(prepared, reply, None, started)


async def answer_async(prepared: Prepared) -> Outcome:
    """AI-07: provayder alohida pool'da, umumiy kutish `TOTAL_TIMEOUT + 1` s.

    Navbatdagi (hali boshlanmagan) chaqiruv bekor qilinadi; ishlayotgani tugaguncha davom etadi
    (pulli) — qulf `_release_when_done` bilan shu tugaganda bo'shaydi.
    """
    started = time.monotonic()
    reply: guard.Reply | None = None
    error: BaseException | None = None
    deferred = False
    future = _TUTOR_POOL.submit(
        guard.generate, get_provider(), prepared.prompt, prepared.guard, prepared.limits
    )
    wrapped: asyncio.Future[guard.Reply] = asyncio.wrap_future(future)
    try:
        reply = await asyncio.wait_for(wrapped, timeout=TOTAL_TIMEOUT + 1.0)
    except asyncio.CancelledError:
        _release_when_done(future, prepared)
        raise
    except TimeoutError:
        error = AiUnavailable("timeout")
        deferred = True
        _release_when_done(future, prepared, refund=True)
    except Exception as exc:
        error = exc
    return await sync_to_async(finish, thread_sensitive=True)(
        prepared, reply, error, started, deferred=deferred
    )


def finish(
    prepared: Prepared,
    reply: guard.Reply | None,
    error: BaseException | None,
    started: float,
    *,
    deferred: bool = False,
) -> Outcome:
    """Natijani yozish, log va kvota. `deferred` (timeout): kvota va qulfni pool callback beradi."""
    ctx = prepared.ctx
    log = {
        "event": "tutor.answer",
        "student_id": ctx.student.pk,
        "topic": ctx.topic.code,
        "mode": ctx.mode.value,
        "help_level": ctx.help.level,
        "prompt_version": prompts.VERSION,
    }
    try:
        if error is None and reply is not None:
            try:
                ms = _ms(started)
                _save(ctx, reply, TutorOutcome.OK)
                if reply.calls > 1:
                    quota.add_platform_call(prepared.ticket.day)
                monitoring.count_ai_request(ctx.student.pk, ctx.section.pk, ctx.topic.pk)
                realtime.publish_student(ctx.section, ctx.topic, ctx.student.pk)
            except Exception:
                logger.exception(
                    "tutor.error", extra={**log, "outcome": "error", "ms": _ms(started)}
                )
                quota.release(prepared.ticket)
                return _ai_error()
            logger.info(
                "tutor.answer",
                extra={
                    **log,
                    "outcome": "ok",
                    "ms": ms,
                    "leak_score": reply.leak_score,
                    "leak_blocked": reply.blocked,
                    "rejected": list(reply.rejected),
                },
            )
            return Outcome(
                status.HTTP_200_OK,
                {
                    "answer": reply.answer,
                    "help_level": ctx.help.level,
                    "remaining": prepared.ticket.remaining,
                    **prepared.ticket.hearts.payload(),
                },
            )
        if isinstance(error, AiUnavailable):
            logger.warning(
                "tutor.unavailable",
                extra={**log, "outcome": "unavailable", "reason": error.reason, "ms": _ms(started)},
            )
            # #552: faqat vaqtinchalik xatoda (timeout, 5xx, tarmoq) kvota qaytadi.
            if not deferred and error.refundable:
                quota.release(prepared.ticket)
            _save_safe(ctx, guard.Reply(""), TutorOutcome.UNAVAILABLE)
            return Outcome(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                {"code": "ai_unavailable", "detail": AI_UNAVAILABLE},
            )
        logger.error(
            "tutor.error", extra={**log, "outcome": "error", "ms": _ms(started)}, exc_info=error
        )
        quota.release(prepared.ticket)
        return _ai_error()
    finally:
        if not deferred:
            quota.release_inflight(ctx.student.pk, prepared.lock_token)


def limit_outcome(scope: str, student_id: int, left: Hearts | None = None) -> Outcome:
    logger.info(
        "tutor.limit", extra={"event": "tutor.limit", "student_id": student_id, "scope": scope}
    )
    body: dict[str, Any]
    if scope == "hearts" and left is not None:
        body = {
            "code": "ai_no_hearts",
            "detail": AI_NO_HEARTS.format(minutes=math.ceil(HEART_EVERY.total_seconds() / 60)),
            **left.payload(),
        }
    elif scope == "student":
        body = {
            "code": "ai_daily_limit",
            "detail": AI_DAILY_LIMIT.format(limit=settings.AI_DAILY_LIMIT_PER_STUDENT),
        }
    else:
        body = {"code": "ai_total_limit", "detail": AI_TOTAL_LIMIT}
    return Outcome(status.HTTP_429_TOO_MANY_REQUESTS, body)


def _ai_error() -> Outcome:
    return Outcome(
        status.HTTP_500_INTERNAL_SERVER_ERROR, {"code": "ai_error", "detail": AI_UNAVAILABLE}
    )


def _ms(started: float) -> int:
    return round((time.monotonic() - started) * 1000)


def _release_when_done(
    future: asyncio.Future[Any] | Future[Any],
    prepared: Prepared,
    *,
    refund: bool = False,
) -> None:
    """Provayder chaqiruvi fonda davom etadi va pulli — qulf faqat u tugaganda bo'shaydi.

    Mijoz uzildi (#448, `refund=False`): kvota qaytarilmaydi (aks holda uzib-uzib so'rash kunlik va
    platforma limitini chetlab o'tadi). Timeout (#493, `refund=True`): talaba javob olmadi — kvota
    ham qaytadi, lekin faqat chaqiruv tugagach: shu orada ikkinchi pulli so'rov boshlanmaydi.
    Callback event loop'ga bog'liq emas (`concurrent.futures.Future`): javob qaytgandan keyin ham
    ishlaydi.
    """

    def _done(_: object) -> None:
        try:
            _TUTOR_POOL.submit(_release_late, prepared, refund=refund)
        except RuntimeError:  # pool yopilgan (jarayon tugayapti) — qulf TTL bilan o'zi ketadi
            logger.warning("tutor.release_skipped", extra={"student_id": prepared.ctx.student.pk})

    future.add_done_callback(_done)


def _release_late(prepared: Prepared, *, refund: bool) -> None:
    """Kechiktirilgan bo'shatish (pool thread'ida): kvota (DB) yiqilsa ham qulf bo'shaydi."""
    try:
        if refund:
            quota.release(prepared.ticket)
    except Exception:
        logger.exception("tutor.refund_failed", extra={"student_id": prepared.ctx.student.pk})
    finally:
        try:
            quota.release_inflight(prepared.ctx.student.pk, prepared.lock_token)
        finally:
            if refund:
                close_old_connections()


def _save(ctx: Context, reply: guard.Reply, outcome: TutorOutcome) -> None:
    TutorRequest.objects.create(
        student=ctx.student,
        section=ctx.section,
        topic=ctx.topic,
        mode=ctx.mode,
        question=ctx.question,
        answer=reply.answer,
        outcome=outcome,
        prompt_version=prompts.VERSION,
        leak_score=None if reply.leak_score is None else round(Decimal(reply.leak_score), 3),
        leak_blocked=reply.blocked,
        step_key=ctx.step_key,
        help_level=ctx.help.level,
    )


def _save_safe(ctx: Context, reply: guard.Reply, outcome: TutorOutcome) -> None:
    try:
        _save(ctx, reply, outcome)
    except Exception:
        logger.exception("tutor.save_failed", extra={"event": "tutor.save_failed"})
