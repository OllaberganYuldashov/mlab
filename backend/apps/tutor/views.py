"""Ustoz-AI proksisi (AI-04, AI-07; I4-12).

Talaba: `POST /api/labs/{code}/tutor` `{question, code?}` → `{answer}`. Faqat tasdiqlangan guruh
a'zosi, o'z kursidagi mavzu (boshqasi — 404). Guruhda AI o'chiq — 403 `ai_disabled`.
Provayderga faqat savol, kod va mavzu (AI-04, `privacy.redact`); kalit faqat serverda.
AI javob bermasa — 503 `ai_unavailable` (ichki sabab faqat logda). Talaba bo'yicha throttle.
Rejimlar (AI-01) — #229; kunlik limit va murojaatlar logi (AI-05, AI-06) — #230.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from django.conf import settings
from django.core.cache import cache
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from apps.accounts.permissions import IsStudent
from apps.labs.views import _student_context
from apps.sections.settings import effective_settings
from apps.tutor import prompts
from apps.tutor.privacy import redact
from apps.tutor.providers import AiUnavailable, TutorPrompt, get_provider

logger = logging.getLogger("mlab.tutor")

MAX_QUESTION = 2_000
MAX_CODE = 20_000

AI_DISABLED = "Bu guruhda AI yordamchi o'chirilgan."
AI_UNAVAILABLE = "AI yordamchi hozir javob bera olmadi. Birozdan keyin qayta urinib ko'ring."
AI_BUSY = "Oldingi savolingizga javob tayyorlanmoqda. Javobni kuting."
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


AnswerOut = inline_serializer("TutorAnswerOut", {"answer": serializers.CharField()})
ErrorOut = inline_serializer(
    "TutorErrorOut", {"code": serializers.CharField(), "detail": serializers.CharField()}
)


class TutorAskView(APIView):
    """AI-04: talaba savoli server orqali AI provayderiga."""

    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (TutorThrottle,)

    @extend_schema(
        request=_AskIn,
        responses={
            200: AnswerOut,
            403: OpenApiResponse(ErrorOut, description="AI o'chiq yoki guruh a'zosi emas"),
            429: OpenApiResponse(ErrorOut, description="Oldingi savol javobi kutilmoqda"),
            503: OpenApiResponse(ErrorOut, description="AI javob bermadi"),
        },
        summary="Ustoz-AI savoli",
    )
    def post(self, request: Request, code: str) -> Response:
        student, section, topic = _student_context(request.user, code)
        data = _AskIn(data=request.data)
        data.is_valid(raise_exception=True)
        if not effective_settings(section).ai_enabled:
            return Response(
                {"code": "ai_disabled", "detail": AI_DISABLED}, status=status.HTTP_403_FORBIDDEN
            )
        prompt = TutorPrompt(
            system=prompts.SYSTEM_PROMPT,
            question=redact(data.validated_data["question"], student),
            code=redact(data.validated_data["code"], student),
            topic=redact(f"{topic.code}. {topic.title}", student),
        )
        lock = f"ai-tutor-inflight:{student.pk}"
        if not cache.add(lock, 1, INFLIGHT_TTL):
            return Response(
                {"code": "ai_busy", "detail": AI_BUSY}, status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        try:
            return self._answer(prompt, student.pk, topic.code)
        finally:
            cache.delete(lock)

    def _answer(self, prompt: TutorPrompt, student_id: int, topic_code: str) -> Response:
        started = time.monotonic()
        log = {
            "event": "tutor.answer",
            "student_id": student_id,
            "topic": topic_code,
            "prompt_version": prompts.VERSION,
        }
        try:
            answer = get_provider().answer(prompt)
        except AiUnavailable as exc:
            ms = round((time.monotonic() - started) * 1000)
            logger.warning(
                "tutor.unavailable",
                extra={**log, "outcome": "unavailable", "reason": exc.reason, "ms": ms},
            )
            return Response(
                {"code": "ai_unavailable", "detail": AI_UNAVAILABLE},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        ms = round((time.monotonic() - started) * 1000)
        logger.info("tutor.answer", extra={**log, "outcome": "ok", "ms": ms})
        return Response({"answer": answer})
