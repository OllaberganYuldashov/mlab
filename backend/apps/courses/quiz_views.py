"""Mavzu testi API (I2-07; CNT-06). Faqat kursga a'zo talaba; boshqa talabaning urinishi — 404."""

from __future__ import annotations

import re
from typing import Any

from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsStudent
from apps.courses.models import Course, Question, QuizAttempt, Topic
from apps.courses.quiz import (
    QuizRefused,
    attempt_payload,
    save_answers,
    start_attempt,
    submit_attempt,
)
from apps.courses.views import _course_for
from apps.sections.access import can_access_course, ensure_topic_unlocked
from apps.sections.sequence import Stage
from config.api import UserSettingThrottle

_POSITION_RE = re.compile(r"[0-9]{1,3}")
MAX_ANSWERS = 100

AttemptOut = inline_serializer(
    "QuizAttemptOut",
    {
        "id": serializers.IntegerField(),
        "number": serializers.IntegerField(),
        "deadline": serializers.DateTimeField(),
        "server_time": serializers.DateTimeField(),
        "submitted_at": serializers.DateTimeField(allow_null=True),
        "score": serializers.IntegerField(allow_null=True),
        "max_score": serializers.IntegerField(),
        "questions": inline_serializer(
            "QuizQuestionOut",
            {
                "position": serializers.IntegerField(),
                "text": serializers.CharField(),
                "options": serializers.ListField(child=serializers.CharField()),
                "chosen": serializers.IntegerField(required=False, allow_null=True),
                "answer": serializers.IntegerField(required=False),
                "correct": serializers.BooleanField(required=False),
            },
            many=True,
        ),
    },
)


def _student_topic(user: Any, code: str) -> tuple[User, Course, Topic]:
    course = _course_for(user)
    assert isinstance(user, User)  # noqa: S101 — IsStudent va _course_for kafolatlaydi
    topic = Topic.objects.filter(course=course, code=code).first()
    if topic is None:
        raise NotFound
    ensure_topic_unlocked(user, topic, Stage.QUIZ)  # ACC-13
    return user, course, topic


def _refused(exc: QuizRefused) -> Response:
    return Response({"code": exc.code, "detail": exc.detail}, status=status.HTTP_409_CONFLICT)


QuizSummaryOut = inline_serializer(
    "QuizSummary",
    {
        "settings": inline_serializer(
            "QuizSettings",
            {
                "questions": serializers.IntegerField(),
                "minutes": serializers.IntegerField(),
                "attempts": serializers.IntegerField(),
            },
        ),
        "available_questions": serializers.IntegerField(),
        "used_attempts": serializers.IntegerField(),
        "active_attempt": serializers.IntegerField(allow_null=True),
        "attempts": inline_serializer(
            "QuizAttemptBrief",
            {
                "id": serializers.IntegerField(),
                "number": serializers.IntegerField(),
                "score": serializers.IntegerField(allow_null=True),
                "max_score": serializers.IntegerField(),
                "submitted_at": serializers.DateTimeField(allow_null=True),
            },
            many=True,
        ),
    },
)


def summary_payload(user: User, course: Course, topic: Topic, *, preview: bool) -> dict[str, Any]:
    """Sozlamalar va foydalanuvchining shu turdagi (talaba yoki preview) urinishlari."""
    attempts = list(
        QuizAttempt.objects.filter(student=user, topic=topic, preview=preview).order_by("number")
    )
    active = next((a.pk for a in attempts if a.submitted_at is None), None)
    return {
        "settings": {
            "questions": course.quiz_questions,
            "minutes": course.quiz_minutes,
            "attempts": course.quiz_attempts,
        },
        "available_questions": Question.objects.filter(topic=topic, is_active=True).count(),
        "used_attempts": len(attempts),
        "active_attempt": active,
        "attempts": [
            {
                "id": a.pk,
                "number": a.number,
                "score": a.score,
                "max_score": a.max_score,
                "submitted_at": a.submitted_at,
            }
            for a in attempts
        ],
    }


class QuizSummaryView(APIView):
    permission_classes = (IsStudent,)

    @extend_schema(
        responses={200: QuizSummaryOut}, summary="Mavzu testi: sozlamalar va mening urinishlarim"
    )
    def get(self, request: Request, code: str) -> Response:
        student, course, topic = _student_topic(request.user, code)
        return Response(summary_payload(student, course, topic, preview=False))


class QuizStartThrottle(UserSettingThrottle):
    scope = "quiz-start"
    setting_name = "QUIZ_START_RATE"


class QuizAnswersThrottle(UserSettingThrottle):
    scope = "quiz-answers"
    setting_name = "QUIZ_ANSWERS_RATE"


class QuizSubmitThrottle(UserSettingThrottle):
    scope = "quiz-submit"
    setting_name = "QUIZ_SUBMIT_RATE"


class QuizStartView(APIView):
    permission_classes = (IsStudent,)
    throttle_classes = (QuizStartThrottle,)

    @extend_schema(
        request=None, responses={200: AttemptOut, 201: AttemptOut}, summary="Testni boshlash"
    )
    def post(self, request: Request, code: str) -> Response:
        student, course, topic = _student_topic(request.user, code)
        try:
            attempt, created = start_attempt(student, course, topic)
        except QuizRefused as exc:
            return _refused(exc)
        return Response(
            attempt_payload(attempt),
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


def _own_attempt(user: Any, attempt_id: int, *, write: bool = False) -> QuizAttempt:
    """O'z urinishi; begonaniki — 404. Yozish (#413, SEC-07): faqat kursga hali a'zo bo'lsa —
    guruhdan chiqarilgan talaba natijasini ko'radi, lekin javob saqlay/topshira olmaydi (403)."""
    if not isinstance(user, User):
        raise PermissionDenied
    attempt = (
        QuizAttempt.objects.filter(pk=attempt_id, student=user, preview=False)
        .select_related("topic__course")
        .first()
    )
    if attempt is None:
        raise NotFound
    if write and not can_access_course(user, attempt.topic.course):
        raise PermissionDenied("Siz endi bu kurs guruhida emassiz.")
    if write:
        # ACC-13: urinish ochiq paytda guruhda qat'iy ketma-ketlik yoqilgan bo'lishi mumkin.
        ensure_topic_unlocked(user, attempt.topic, Stage.QUIZ)
    return attempt


class QuizAttemptView(APIView):
    permission_classes = (IsStudent,)

    @extend_schema(
        responses={200: AttemptOut}, summary="Urinish (javoblar faqat topshirilgandan keyin)"
    )
    def get(self, request: Request, attempt_id: int) -> Response:
        return Response(attempt_payload(_own_attempt(request.user, attempt_id)))


def _parse_answers(data: Any) -> dict[int, int]:
    raw = data.get("answers") if isinstance(data, dict) else None
    if not isinstance(raw, dict):
        raise ValidationError({"answers": ["{tartib: variant} obyekti"]})
    if len(raw) > MAX_ANSWERS:
        raise ValidationError({"answers": [f"ko'pi bilan {MAX_ANSWERS} ta javob"]})
    answers: dict[int, int] = {}
    for key, value in raw.items():
        # Faqat ASCII raqamlar: "²" kabi Unicode raqam `int()` da 500 berardi.
        if not _POSITION_RE.fullmatch(str(key)) or type(value) is not int:
            raise ValidationError({"answers": ["kalit — savol tartibi, qiymat — variant raqami"]})
        answers[int(key)] = value
    return answers


class QuizAnswersView(APIView):
    """CNT-06 (#349): ochiq urinishda belgilangan javoblarni oraliq saqlash (idempotent)."""

    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (QuizAnswersThrottle,)

    @extend_schema(
        request=inline_serializer(
            "QuizAnswersIn", {"answers": serializers.DictField(child=serializers.IntegerField())}
        ),
        responses={
            200: inline_serializer(
                "QuizAnswersOut",
                {"saved": serializers.IntegerField(), "server_time": serializers.DateTimeField()},
            )
        },
        summary="Test javoblarini oraliq saqlash",
    )
    def patch(self, request: Request, attempt_id: int) -> Response:
        attempt = _own_attempt(request.user, attempt_id, write=True)
        answers = _parse_answers(request.data)
        try:
            save_answers(attempt.pk, attempt.student, answers)
        except QuizRefused as exc:
            return _refused(exc)
        except ValueError as exc:
            raise ValidationError({"answers": [str(exc)]}) from exc
        return Response({"saved": len(answers), "server_time": timezone.now()})


class QuizSubmitView(APIView):
    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (QuizSubmitThrottle,)

    @extend_schema(
        request=inline_serializer(
            "QuizSubmitIn", {"answers": serializers.DictField(child=serializers.IntegerField())}
        ),
        responses={200: AttemptOut},
        summary="Testni topshirish",
    )
    def post(self, request: Request, attempt_id: int) -> Response:
        attempt = _own_attempt(request.user, attempt_id, write=True)
        answers = _parse_answers(request.data)
        try:
            done = submit_attempt(attempt.pk, attempt.student, answers)
        except QuizRefused as exc:
            return _refused(exc)
        except ValueError as exc:
            raise ValidationError({"answers": [str(exc)]}) from exc
        return Response(attempt_payload(done))
