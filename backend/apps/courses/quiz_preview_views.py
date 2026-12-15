"""O'qituvchining ko'rib chiqish rejimi (AGR-10, #650): mavzu testini talaba kabi ishlash.

`GET  /api/sections/{id}/preview/topics/{mavzu}/quiz` — sozlamalar va preview urinishlari;
`POST .../quiz/attempts` — boshlash; `GET|PATCH|POST /api/sections/{id}/preview/quiz/attempts/{aid}`
(`/answers`, `/submit`) — urinish, oraliq saqlash va topshirish.

- Faqat guruh egasi o'qituvchi yoki admin (`visible_section`); boshqalar — 404/403 (IDOR).
  Guruh har so'rovda qayta tekshiriladi: guruhdan ajralgan o'qituvchi urinishni davom ettirmaydi.
- Urinish o'qituvchining o'zida (`QuizAttempt.preview`, DB trigger faqat xodimga ruxsat beradi);
  talaba urinishlar limiti qo'llanmaydi, rasmiy hisoblarga tushmaydi.
- Savollar, vaqt, throttle va to'g'ri javoblarni oshkor qilish qoidasi — talabaniki bilan bir xil
  (`apps.courses.quiz` funksiyalari).
"""

from __future__ import annotations

from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import STAFF_OR_INSTRUCTOR
from apps.courses.models import QuizAttempt, Topic
from apps.courses.quiz import (
    QuizRefused,
    attempt_payload,
    save_answers,
    start_attempt,
    submit_attempt,
)
from apps.courses.quiz_views import (
    AttemptOut,
    QuizAnswersThrottle,
    QuizStartThrottle,
    QuizSubmitThrottle,
    QuizSummaryOut,
    _parse_answers,
    _refused,
    summary_payload,
)
from apps.sections.access import visible_section
from apps.sections.models import Section


def _user(request: Request) -> User:
    user = request.user
    assert isinstance(user, User)  # STAFF_OR_INSTRUCTOR kafolatlaydi  # noqa: S101
    return user


def _section_topic(request: Request, section_id: int, code: str) -> tuple[Section, Topic]:
    """Ko'rinadigan guruh va uning kursidagi mavzu; guruh yoki mavzu yo'q — 404."""
    section = visible_section(request.user, section_id)
    topic = Topic.objects.filter(course_id=section.course_id, code=code).first()
    if topic is None:
        raise NotFound
    return section, topic


def _own_preview(request: Request, section_id: int, attempt_id: int) -> QuizAttempt:
    """O'zining shu guruh kursidagi preview urinishi; talabaniki, begona yoki boshqa kurs — 404."""
    section = visible_section(request.user, section_id)
    attempt = QuizAttempt.objects.filter(
        pk=attempt_id,
        student_id=_user(request).pk,
        preview=True,
        topic__course_id=section.course_id,
    ).first()
    if attempt is None:
        raise NotFound
    return attempt


class PreviewQuizSummaryView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(
        responses={200: QuizSummaryOut},
        summary="Ko'rib chiqish: mavzu testi sozlamalari va preview urinishlari (AGR-10)",
    )
    def get(self, request: Request, section_id: int, code: str) -> Response:
        section, topic = _section_topic(request, section_id, code)
        return Response(summary_payload(_user(request), section.course, topic, preview=True))


class PreviewQuizStartView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    throttle_classes = (QuizStartThrottle,)

    @extend_schema(
        request=None,
        responses={200: AttemptOut, 201: AttemptOut},
        summary="Ko'rib chiqish: testni boshlash (limitsiz, rasmiy hisobga tushmaydi)",
    )
    def post(self, request: Request, section_id: int, code: str) -> Response:
        section, topic = _section_topic(request, section_id, code)
        try:
            attempt, created = start_attempt(_user(request), section.course, topic, preview=True)
        except QuizRefused as exc:
            return _refused(exc)
        return Response(
            attempt_payload(attempt),
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class PreviewQuizAttemptView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(
        responses={200: AttemptOut},
        summary="Ko'rib chiqish: urinish (javoblar faqat topshirilgandan keyin)",
    )
    def get(self, request: Request, section_id: int, attempt_id: int) -> Response:
        return Response(attempt_payload(_own_preview(request, section_id, attempt_id)))


class PreviewQuizAnswersView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    parser_classes = (JSONParser,)
    throttle_classes = (QuizAnswersThrottle,)

    @extend_schema(
        request=inline_serializer(
            "PreviewQuizAnswersIn",
            {"answers": serializers.DictField(child=serializers.IntegerField())},
        ),
        responses={
            200: inline_serializer(
                "PreviewQuizAnswersOut",
                {"saved": serializers.IntegerField(), "server_time": serializers.DateTimeField()},
            )
        },
        summary="Ko'rib chiqish: test javoblarini oraliq saqlash",
    )
    def patch(self, request: Request, section_id: int, attempt_id: int) -> Response:
        attempt = _own_preview(request, section_id, attempt_id)
        answers = _parse_answers(request.data)
        try:
            save_answers(attempt.pk, _user(request), answers, preview=True)
        except QuizRefused as exc:
            return _refused(exc)
        except ValueError as exc:
            raise ValidationError({"answers": [str(exc)]}) from exc
        return Response({"saved": len(answers), "server_time": timezone.now()})


class PreviewQuizSubmitView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    parser_classes = (JSONParser,)
    throttle_classes = (QuizSubmitThrottle,)

    @extend_schema(
        request=inline_serializer(
            "PreviewQuizSubmitIn",
            {"answers": serializers.DictField(child=serializers.IntegerField())},
        ),
        responses={200: AttemptOut},
        summary="Ko'rib chiqish: testni topshirish",
    )
    def post(self, request: Request, section_id: int, attempt_id: int) -> Response:
        attempt = _own_preview(request, section_id, attempt_id)
        answers = _parse_answers(request.data)
        try:
            done = submit_attempt(attempt.pk, _user(request), answers, preview=True)
        except QuizRefused as exc:
            return _refused(exc)
        except ValueError as exc:
            raise ValidationError({"answers": [str(exc)]}) from exc
        return Response(attempt_payload(done))
