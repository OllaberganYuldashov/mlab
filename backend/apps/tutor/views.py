"""Ustoz-AI proksisi (AI-04, AI-07; I4-12).

Talaba: `POST /api/labs/{code}/tutor` `{question, code?}` → `{answer}`. Faqat tasdiqlangan guruh
a'zosi, o'z kursidagi mavzu (boshqasi — 404). Guruhda AI o'chiq — 403 `ai_disabled`.
Provayderga faqat savol, kod va mavzu (AI-04, `privacy.redact`); kalit faqat serverda.
AI javob bermasa — 503 `ai_unavailable` (ichki sabab faqat logda). Talaba bo'yicha throttle.

AI-05 (#230): kunlik limit — talabaga va platformaga (`quota.py`); tugasa 429 `ai_daily_limit`
yoki `ai_total_limit`. Javobda `remaining` — bugun qolgan savollar. Provayder javob bermasa urinish
qaytariladi. AI-06: har murojaat `TutorRequest` ga yoziladi; o'qituvchi —
`GET /api/sections/{id}/students/{student_id}/tutor-log[?topic=M01]` (faqat o'z guruhi,
begona — 404). MON-02: plitkadagi AI murojaatlari soni. Rejimlar (AI-01) — #229 (hozircha guruh
chegarasi yoziladi).
"""

from __future__ import annotations

import logging
import time
from typing import Any, NamedTuple

from django.conf import settings
from django.db.models import QuerySet
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    inline_serializer,
)
from rest_framework import generics, serializers, status
from rest_framework.exceptions import NotFound
from rest_framework.pagination import CursorPagination
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsStudent
from apps.courses.models import AiMode, Topic
from apps.labs.views import _student_context
from apps.monitoring import realtime
from apps.monitoring import service as monitoring
from apps.sections.member_views import STAFF_OR_INSTRUCTOR, _visible_section_id
from apps.sections.models import AccessWindow, Membership, Section
from apps.sections.settings import effective_ai_mode
from apps.tutor import prompts, quota
from apps.tutor.models import TutorOutcome, TutorRequest
from apps.tutor.privacy import redact
from apps.tutor.providers import AiUnavailable, TutorPrompt, get_provider

logger = logging.getLogger("mlab.tutor")

MAX_QUESTION = 2_000
MAX_CODE = 20_000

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
# TTL — provayderning eng uzun kutishidan (2 x 20 s + jitter) katta; jarayon o'lsa qulf o'zi ketadi.
INFLIGHT_TTL = 60


class TutorThrottle(SimpleRateThrottle):
    """Talaba bo'yicha (bir sinf bitta NAT ortida — IP emas). Kunlik limit — #230."""

    scope = "ai-tutor"

    def get_rate(self) -> str:
        return str(settings.AI_TUTOR_RATE)

    def get_cache_key(self, request: Request, view: APIView) -> str:
        return self.cache_format % {"scope": self.scope, "ident": str(request.user.pk)}


class _AskIn(serializers.Serializer[dict[str, Any]]):
    question = serializers.CharField(max_length=MAX_QUESTION, trim_whitespace=True)
    code = serializers.CharField(
        max_length=MAX_CODE, required=False, allow_blank=True, trim_whitespace=False, default=""
    )


StatusOut = inline_serializer(
    "TutorStatusOut",
    {
        "mode": serializers.ChoiceField(choices=AiMode.values),
        "remaining": serializers.IntegerField(min_value=0),
        "limit": serializers.IntegerField(min_value=1),
        "reason": serializers.CharField(allow_null=True),
    },
)
AnswerOut = inline_serializer(
    "TutorAnswerOut",
    {"answer": serializers.CharField(), "remaining": serializers.IntegerField(min_value=0)},
)
ErrorOut = inline_serializer(
    "TutorErrorOut", {"code": serializers.CharField(), "detail": serializers.CharField()}
)


def resolve_ai_mode(
    section: Section, topic: Topic, task_mode: AiMode | str = AiMode.FULL
) -> tuple[AiMode, str | None]:
    """AI-01, ACC-09: samarali AI rejimi va rad etish kodi (`ai_proctored` / `ai_disabled`)."""
    if AccessWindow.objects.filter(section=section, topic=topic, proctored=True).exists():
        return AiMode.OFF, "ai_proctored"
    mode = effective_ai_mode(section, task_mode)
    if mode == AiMode.OFF:
        return AiMode.OFF, "ai_disabled"
    return mode, None


class TutorStatusView(APIView):
    """AI-01, AI-03, AI-05 (#231): talabaga joriy AI rejimi va kunlik qolgan limit."""

    permission_classes = (IsStudent,)

    @extend_schema(
        responses={200: StatusOut},
        summary="Ustoz-AI holati (rejim va qolgan kunlik limit)",
    )
    def get(self, request: Request, code: str) -> Response:
        student, section, topic = _student_context(request.user, code)
        mode, deny_code = resolve_ai_mode(section, topic)
        return Response(
            {
                "mode": mode.value,
                "remaining": quota.remaining(student.pk),
                "limit": int(settings.AI_DAILY_LIMIT_PER_STUDENT),
                "reason": deny_code,
            }
        )


class TutorAskView(APIView):
    """AI-01, AI-02, AI-04, ACC-09: talaba savoli server orqali AI provayderiga."""

    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (TutorThrottle,)

    @extend_schema(
        request=_AskIn,
        responses={
            200: AnswerOut,
            403: OpenApiResponse(
                ErrorOut,
                description="AI o'chiq (`ai_disabled`), nazorat rejimi (`ai_proctored`) "
                "yoki guruh a'zosi emas",
            ),
            429: OpenApiResponse(
                ErrorOut,
                description="Oldingi savol javobi kutilmoqda (`ai_busy`) yoki kunlik limit "
                "tugadi (`ai_daily_limit`, `ai_total_limit`)",
            ),
            503: OpenApiResponse(ErrorOut, description="AI javob bermadi"),
        },
        summary="Ustoz-AI savoli",
    )
    def post(self, request: Request, code: str) -> Response:
        student, section, topic = _student_context(request.user, code)
        data = _AskIn(data=request.data)
        data.is_valid(raise_exception=True)
        mode, deny_code = resolve_ai_mode(section, topic)
        if mode == AiMode.OFF:
            detail = AI_PROCTORED if deny_code == "ai_proctored" else AI_DISABLED
            return Response({"code": deny_code, "detail": detail}, status=status.HTTP_403_FORBIDDEN)
        question = data.validated_data["question"]
        prompt = TutorPrompt(
            system=prompts.build_system_prompt(mode),
            question=redact(question, student),
            code=redact(data.validated_data["code"], student),
            topic=redact(f"{topic.code}. {topic.title}", student),
        )
        lock_token = quota.acquire_inflight(student.pk, INFLIGHT_TTL)
        if lock_token is None:
            return Response(
                {"code": "ai_busy", "detail": AI_BUSY}, status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        try:
            try:
                ticket = quota.check(student.pk)
            except quota.Exhausted as exc:
                return _limit_response(exc.scope, student.pk)
            return self._answer(prompt, _Context(student, section, topic, mode, question), ticket)
        finally:
            quota.release_inflight(student.pk, lock_token)

    def _answer(self, prompt: TutorPrompt, ctx: _Context, ticket: quota.Ticket) -> Response:
        started = time.monotonic()
        log = {
            "event": "tutor.answer",
            "student_id": ctx.student.pk,
            "topic": ctx.topic.code,
            "mode": ctx.mode.value,
            "prompt_version": prompts.VERSION,
        }
        try:
            answer = get_provider().answer(prompt)
            ms = round((time.monotonic() - started) * 1000)
            _save(ctx, answer, TutorOutcome.OK)
            monitoring.count_ai_request(ctx.student.pk, ctx.section.pk, ctx.topic.pk)
            realtime.publish_student(ctx.section, ctx.topic, ctx.student.pk)
        except AiUnavailable as exc:
            ms = round((time.monotonic() - started) * 1000)
            logger.warning(
                "tutor.unavailable",
                extra={**log, "outcome": "unavailable", "reason": exc.reason, "ms": ms},
            )
            quota.release(ticket)
            _save_safe(ctx, "", TutorOutcome.UNAVAILABLE)
            return Response(
                {"code": "ai_unavailable", "detail": AI_UNAVAILABLE},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except Exception:
            ms = round((time.monotonic() - started) * 1000)
            logger.exception("tutor.error", extra={**log, "outcome": "error", "ms": ms})
            quota.release(ticket)
            return Response(
                {"code": "ai_error", "detail": AI_UNAVAILABLE},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        logger.info("tutor.answer", extra={**log, "outcome": "ok", "ms": ms})
        return Response({"answer": answer, "remaining": ticket.remaining})


class _Context(NamedTuple):
    student: User
    section: Section
    topic: Topic
    mode: AiMode
    question: str


def _save(ctx: _Context, answer: str, outcome: TutorOutcome) -> None:
    TutorRequest.objects.create(
        student=ctx.student,
        section=ctx.section,
        topic=ctx.topic,
        mode=ctx.mode,
        question=ctx.question,
        answer=answer,
        outcome=outcome,
        prompt_version=prompts.VERSION,
    )


def _save_safe(ctx: _Context, answer: str, outcome: TutorOutcome) -> None:
    try:
        _save(ctx, answer, outcome)
    except Exception:
        logger.exception("tutor.save_failed", extra={"event": "tutor.save_failed"})


def _limit_response(scope: str, student_id: int) -> Response:
    logger.info(
        "tutor.limit", extra={"event": "tutor.limit", "student_id": student_id, "scope": scope}
    )
    if scope == "student":
        body = {
            "code": "ai_daily_limit",
            "detail": AI_DAILY_LIMIT.format(limit=settings.AI_DAILY_LIMIT_PER_STUDENT),
        }
    else:
        body = {"code": "ai_total_limit", "detail": AI_TOTAL_LIMIT}
    return Response(body, status=status.HTTP_429_TOO_MANY_REQUESTS)


# --- O'qituvchi: murojaatlar logi (AI-06) ----------------------------------------------------


class _LogItem(serializers.ModelSerializer[TutorRequest]):
    topic = serializers.CharField(source="topic.code")

    class Meta:
        model = TutorRequest
        fields = ("id", "topic", "mode", "question", "answer", "outcome", "created_at")
        read_only_fields = fields


class _LogPagination(CursorPagination):
    ordering = ("-created_at", "-id")
    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 200


@extend_schema(
    parameters=[OpenApiParameter("topic", str, required=False, description="Mavzu kodi, M01")],
    summary="Talabaning AI murojaatlari logi (o'qituvchi)",
)
class TutorLogView(generics.ListAPIView[TutorRequest]):
    """AI-06: o'z guruhi (yoki admin) — tasdiqlangan a'zoning shu guruhdagi murojaatlari."""

    serializer_class = _LogItem
    permission_classes = STAFF_OR_INSTRUCTOR
    pagination_class = _LogPagination

    def get_queryset(self) -> QuerySet[TutorRequest]:
        section_id = _visible_section_id(self.request.user, self.kwargs["section_id"])
        student_id = self.kwargs["student_id"]
        if (
            not Membership.objects.approved()
            .filter(section_id=section_id, student_id=student_id)
            .exists()
        ):
            raise NotFound
        rows = TutorRequest.objects.filter(
            section_id=section_id, student_id=student_id
        ).select_related("topic")
        topic = self.request.query_params.get("topic")
        if topic:
            rows = rows.filter(topic__code=topic)
        return rows
