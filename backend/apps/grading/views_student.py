"""Talaba endpoint'lari: topshiriq, urinishlar, tushunish savollari (I3-04; AGR-01, AGR-05).

`GET /api/labs/{mavzu}/assignment` — shart (variant parametrlari bilan), qadamlar va faqat
ko'rinadigan testlar. Yashirin testlar so'rovga umuman kirmaydi (AGR-05). Variant birinchi
ochilishda beriladi (`variants.assign`) va keyin o'zgarmaydi (AGR-08).
Laboratoriya yopiq bo'lsa — 403 `lab_closed` (variant ham berilmaydi).
"""

from __future__ import annotations

import string
from decimal import Decimal
from typing import Any

from django.conf import settings
from django.db.models import Prefetch
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsStudent
from apps.courses.models import Topic
from apps.grading import results, service, variants
from apps.grading.models import (
    Assignment,
    AssignmentStep,
    StudentAssignment,
    Submission,
    SubmissionPolicy,
    TestFile,
    TestKind,
    Understanding,
    WorkKind,
)
from apps.grading.models import SubmissionStatus as SubmissionState
from apps.sections.access import approved_membership_topic, can_access_course
from apps.sections.models import Section
from apps.sections.policy import SubmissionStatus, submission_policy
from apps.sections.settings import effective_settings
from config.api import UserSettingThrottle, inline_factory


class AssignmentStepOut(serializers.Serializer[dict[str, Any]]):
    key = serializers.CharField()
    title = serializers.CharField()
    points = serializers.IntegerField()
    visible_test = serializers.CharField(allow_null=True)


AssignmentOut = inline_serializer(
    "MyAssignmentOut",
    {
        "code": serializers.CharField(),
        "title": serializers.CharField(),
        "level": serializers.CharField(),
        "statement": serializers.CharField(),
        "params": serializers.JSONField(),
        "steps": AssignmentStepOut(many=True),
        "has_challenge": serializers.BooleanField(),
        "challenge": serializers.CharField(allow_null=True),
    },
)


def render_statement(template: str, params: dict[str, Any]) -> str:
    """`{nom}` o'rniga parametr qiymati. `{a.b}`, `{a[0]}`, `{a:fmt}` — o'zgarishsiz matn.

    `str.format` ishlatilmaydi: u atributlarga kirishga yo'l qo'yadi (`{x.__class__}`).
    Noma'lum maydon ham o'zgarishsiz qoladi; `{{` va `}}` — oddiy qavs.
    """
    out: list[str] = []
    for literal, field, spec, conversion in string.Formatter().parse(template):
        out.append(literal)
        if field is None:
            continue
        if field in params and not spec and conversion is None:
            out.append(str(params[field]))
        else:
            suffix = (f"!{conversion}" if conversion else "") + (f":{spec}" if spec else "")
            out.append("{" + field + suffix + "}")
    return "".join(out)


def _topic_assignment(section: Section, topic: Topic) -> Assignment | None:
    return (
        Assignment.objects.filter(course_id=section.course_id, topic_code=topic.code)
        .order_by("code")
        .first()
    )


def _no_assignment() -> Response:
    return Response(
        {"code": "no_assignment", "detail": "Bu mavzuda topshiriq yo'q."},
        status=status.HTTP_404_NOT_FOUND,
    )


CooldownOut = inline_serializer(
    "SubmissionCooldownOut",
    {
        "code": serializers.CharField(),
        "detail": serializers.CharField(),
        "retry_after": serializers.IntegerField(),
    },
)


def cooldown_response(exc: service.SubmissionCooldown) -> Response:
    """#547: ketma-ket vaqt tugashi — 429 `submission_cooldown` va `Retry-After`."""
    return Response(
        {
            "code": "submission_cooldown",
            "detail": (
                "Oxirgi urinishlarda vaqt tugadi. "
                f"{exc.retry_after} soniyadan keyin qayta topshiring."
            ),
            "retry_after": exc.retry_after,
        },
        status=status.HTTP_429_TOO_MANY_REQUESTS,
        headers={"Retry-After": str(exc.retry_after)},
    )


def _lab_closed() -> Response:
    return Response(
        {"code": "lab_closed", "detail": "Laboratoriya yopiq."},
        status=status.HTTP_403_FORBIDDEN,
    )


class MyAssignmentView(APIView):
    permission_classes = (IsStudent,)

    @extend_schema(responses={200: AssignmentOut}, summary="Mening topshirig'im (shart va testlar)")
    def get(self, request: Request, code: str) -> Response:
        student, section, topic = approved_membership_topic(request.user, code)
        if submission_policy(section, topic, timezone.now()) == SubmissionStatus.CLOSED:
            return _lab_closed()
        assignment = _topic_assignment(section, topic)
        if assignment is None:
            return _no_assignment()
        record = variants.assign(student, assignment)
        return Response(assignment_payload(record, assignment))


def assignment_payload(record: StudentAssignment, assignment: Assignment) -> dict[str, Any]:
    """Shart (variant parametrlari bilan), qadamlar va faqat ko'rinadigan testlar (AGR-05).

    Talaba va o'qituvchining ko'rib chiqish rejimi (AGR-10) uchun umumiy.
    """
    params = record.variant.params
    visible = TestFile.objects.filter(kind=TestKind.VISIBLE)
    steps = AssignmentStep.objects.filter(
        assignment=assignment, kind=WorkKind.LAB
    ).prefetch_related(Prefetch("tests", queryset=visible, to_attr="visible"))
    return {
        "code": assignment.code,
        "title": assignment.title,
        "level": record.level,
        "statement": render_statement(assignment.statement, params),
        "params": params,
        "steps": [
            {
                "key": s.key,
                "title": s.title,
                "points": s.points,
                "visible_test": s.visible[0].source if s.visible else None,
            }
            for s in steps
        ],
        # ADP-03: challenge faqat to'liq ball (o'z vaqtida) olingandan keyin ochiladi.
        "has_challenge": bool(assignment.challenge),
        "challenge": assignment.challenge if challenge_unlocked(record, assignment) else None,
    }


def challenge_unlocked(record: StudentAssignment, assignment: Assignment) -> bool:
    """ADP-03: oyna ichida (o'z vaqtida, rasmiy) 100 ball olingan urinish bor; keyin ochiq qoladi.

    Challenge bali asosiy ballga ta'sir qilmaydi (GRD-01): u alohida, R1 da o'qituvchi ko'radi.
    """
    if not assignment.challenge:
        return False
    return Submission.objects.filter(
        student_assignment=record,
        kind=WorkKind.LAB,
        status=SubmissionState.DONE,
        policy=SubmissionPolicy.ON_TIME,
        final_score__gte=100,
        understanding__in=[Understanding.NONE, Understanding.PASSED],
    ).exists()


# --- Topshirish (I3-07; AGR-02, AGR-04, ACC-06, ACC-07) ---

MAX_CODE = 200_000  # belgi: notebook kodi (runner kirishi 2 MB gacha — testlar bilan)

_POLICY = {
    SubmissionStatus.ON_TIME: SubmissionPolicy.ON_TIME,
    SubmissionStatus.LATE: SubmissionPolicy.LATE,
    SubmissionStatus.PRACTICE: SubmissionPolicy.PRACTICE,
}


class LabSubmitThrottle(SimpleRateThrottle):
    """Talaba bo'yicha (bir sinf bitta NAT ortida). Navbatni bitta talaba to'ldirib qo'ymasin."""

    scope = "lab-submit"

    def get_rate(self) -> str:
        return str(settings.LAB_SUBMIT_RATE)

    def allow_request(self, request: Request, view: APIView) -> bool:
        return request.method != "POST" or super().allow_request(request, view)

    def get_cache_key(self, request: Request, view: APIView) -> str:
        return self.cache_format % {"scope": self.scope, "ident": str(request.user.pk)}


class _SubmitIn(serializers.Serializer[dict[str, Any]]):
    code = serializers.CharField(max_length=MAX_CODE, allow_blank=False, trim_whitespace=False)

    def to_internal_value(self, data: Any) -> dict[str, Any]:
        # CharField sonni satrga aylantiradi — kod faqat JSON satr bo'lsin.
        if isinstance(data, dict) and "code" in data and not isinstance(data["code"], str):
            raise serializers.ValidationError({"code": ["Kod satr bo'lishi kerak."]})
        value: dict[str, Any] = super().to_internal_value(data)
        return value


# #414: sxema maydonlari — fabrika funksiyalar. Bitta Field (yoki ichki serializer) obyekti
# ikki joyda e'lon qilinsa drf-spectacular uni jim tashlab yuboradi; har chaqiruv — yangi obyekt.
def submission_fields() -> dict[str, serializers.Field[Any, Any, Any, Any]]:
    return {
        "id": serializers.IntegerField(),
        "kind": serializers.ChoiceField(choices=WorkKind.values),
        "status": serializers.ChoiceField(choices=SubmissionState.values),
        "position": serializers.IntegerField(),
        "policy": serializers.ChoiceField(choices=SubmissionPolicy.values),
        "score": serializers.IntegerField(allow_null=True),
        "final_score": serializers.DecimalField(max_digits=5, decimal_places=2, allow_null=True),
        "created_at": serializers.DateTimeField(),
        "finished_at": serializers.DateTimeField(allow_null=True),
        "understanding": serializers.ChoiceField(choices=Understanding.values),
    }


def assignment_step_fields() -> dict[str, serializers.Field[Any, Any, Any, Any]]:
    return {
        "key": serializers.CharField(),
        "title": serializers.CharField(),
        "points": serializers.IntegerField(),
        "visible_test": serializers.CharField(allow_null=True),
    }


def question_fields() -> dict[str, serializers.Field[Any, Any, Any, Any]]:
    return {
        "text": serializers.CharField(),
        "options": serializers.ListField(child=serializers.CharField()),
    }


def best_score() -> serializers.DecimalField:
    return serializers.DecimalField(max_digits=5, decimal_places=2, allow_null=True)


# `SubmissionResult` (null — hali baholanmagan): qadamlar va ularning testlari.
_result = inline_factory(
    "SubmissionResult",
    {
        "code_error": serializers.CharField(allow_null=True),
        "steps": inline_serializer(
            "ResultStep",
            {
                "key": serializers.CharField(),
                "title": serializers.CharField(),
                "points": serializers.IntegerField(),
                "score": serializers.IntegerField(),
                "passed": serializers.IntegerField(),
                "total": serializers.IntegerField(),
                "tests": inline_serializer(
                    "ResultTest",
                    {
                        "name": serializers.CharField(),
                        "visible": serializers.BooleanField(),
                        "passed": serializers.BooleanField(),
                        "message": serializers.CharField(),
                    },
                    many=True,
                ),
            },
            many=True,
        ),
    },
)


def result_out() -> Any:
    return _result(allow_null=True)


SubmissionOut = inline_serializer("SubmissionOut", submission_fields())
SubmissionDetailOut = inline_serializer(
    "SubmissionDetailOut",
    {
        **submission_fields(),
        "result": result_out(),
        "questions": inline_serializer(
            "PendingQuestion", question_fields(), many=True, allow_null=True
        ),
    },
)
SubmissionListOut = inline_serializer(
    "SubmissionListOut",
    {
        "best_final_score": best_score(),
        "submissions": inline_serializer("SubmissionItem", submission_fields(), many=True),
    },
)


def _steps(assignment_id: int, kind: str = WorkKind.LAB) -> list[tuple[str, str, int]]:
    return list(
        AssignmentStep.objects.filter(assignment_id=assignment_id, kind=kind)
        .order_by("order")
        .values_list("key", "title", "points")
    )


def _decimal(value: Decimal | None) -> str | None:
    return None if value is None else str(value)


def _out(submission: Submission) -> dict[str, Any]:
    return {
        **service.status_payload(submission),
        "kind": submission.kind,
        "created_at": submission.created_at,
        "finished_at": submission.finished_at,
    }


class MySubmissionsView(APIView):
    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (LabSubmitThrottle,)

    @extend_schema(responses={200: SubmissionListOut}, summary="Mening urinishlarim (oxirgi 20)")
    def get(self, request: Request, code: str) -> Response:
        student, section, topic = approved_membership_topic(request.user, code)
        assignment = _topic_assignment(section, topic)
        if assignment is None:
            return _no_assignment()
        record = StudentAssignment.objects.filter(student=student, assignment=assignment).first()
        return Response(submissions_payload(record))

    @extend_schema(
        request=_SubmitIn,
        responses={202: SubmissionOut, 429: CooldownOut},
        summary="Topshirish: kod navbatga qo'yiladi (yashirin testlar sandbox'da)",
    )
    def post(self, request: Request, code: str) -> Response:
        student, section, topic = approved_membership_topic(request.user, code)
        data = _SubmitIn(data=request.data)
        data.is_valid(raise_exception=True)
        policy = submission_policy(section, topic, timezone.now())
        if policy == SubmissionStatus.CLOSED:
            return _lab_closed()
        assignment = _topic_assignment(section, topic)
        if assignment is None:
            return _no_assignment()
        record = variants.assign(student, assignment)
        return submit(
            record,
            data.validated_data["code"],
            policy=_POLICY[policy],
            penalty_percent=effective_settings(section).late_penalty_percent,
        )


def submissions_payload(record: StudentAssignment | None) -> dict[str, Any]:
    """Oxirgi 20 urinish va eng yuqori ball. AGR-10: preview'da hammasi mashq — eng yuqorisi
    mashq urinishlari orasidan (rasmiy ballga baribir kirmaydi)."""
    rows = (
        Submission.objects.filter(student_assignment=record, kind=WorkKind.LAB).order_by(
            "-created_at"
        )[:20]
        if record
        else []
    )
    best = results.best_score(record, include_practice=bool(record and record.preview))
    return {"best_final_score": _decimal(best), "submissions": [_out(s) for s in rows]}


def submit(record: StudentAssignment, code: str, *, policy: str, penalty_percent: int) -> Response:
    """Navbatga qo'yish (AGR-02): ochiq urinish — 409, ketma-ket vaqt tugashi — 429 (#547)."""
    try:
        submission = service.enqueue(record, code, policy=policy, penalty_percent=penalty_percent)
    except service.SubmissionPending:
        return Response(
            {"code": "submission_pending", "detail": "Oldingi urinish hali tekshirilmoqda."},
            status=status.HTTP_409_CONFLICT,
        )
    except service.SubmissionCooldown as exc:
        return cooldown_response(exc)
    return Response(_out(submission), status=status.HTTP_202_ACCEPTED)


class MySubmissionView(APIView):
    """Qayta ulanishda holat (AGR-04). Begona urinish — 404 (mavjudligi ham oshkor emas)."""

    permission_classes = (IsStudent,)

    @extend_schema(
        responses={200: SubmissionDetailOut}, summary="Urinish holati va natijasi (AGR-05)"
    )
    def get(self, request: Request, submission_id: int) -> Response:
        submission = (
            Submission.objects.filter(
                pk=submission_id, student_assignment__student_id=request.user.pk
            )
            .select_related("student_assignment__variant")
            .first()
        )
        if submission is None:
            raise NotFound
        return Response(submission_detail(submission))


def submission_detail(submission: Submission) -> dict[str, Any]:
    """Urinish holati, talabaga ko'rinadigan natija (AGR-05) va kutilayotgan savollar (INT-02)."""
    steps = _steps(submission.student_assignment.assignment_id, submission.kind)
    return {
        **_out(submission),
        "result": results.student_result(submission, steps),
        "questions": _pending_questions(submission),
    }


def _pending_questions(submission: Submission) -> list[dict[str, Any]] | None:
    """INT-02: javob kutilayotgan savollar — matn va variantlar, to'g'ri javobsiz."""
    if submission.understanding != Understanding.PENDING:
        return None
    asked = submission.asked_questions()  # AGR-05 (#409): urinish paytidagi nusxa
    if asked is None:
        return None
    return [{"text": q["text"], "options": q["options"]} for q in asked]


class _AnswersIn(serializers.Serializer[dict[str, Any]]):
    answers = serializers.ListField(child=serializers.IntegerField(min_value=0), max_length=10)


class SubmissionAnswersThrottle(UserSettingThrottle):
    scope = "submission-answers"
    setting_name = "SUBMISSION_ANSWERS_RATE"


class SubmissionAnswersView(APIView):
    """INT-02: tushunish savollariga javob (bir marta); noto'g'ri bo'lsa ball 50 gacha."""

    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (SubmissionAnswersThrottle,)

    @extend_schema(
        request=_AnswersIn, responses={200: SubmissionOut}, summary="Tushunish savollariga javob"
    )
    def post(self, request: Request, submission_id: int) -> Response:
        data = _AnswersIn(data=request.data)
        data.is_valid(raise_exception=True)
        own = (
            Submission.objects.filter(
                pk=submission_id, student_assignment__student_id=request.user.pk
            )
            .select_related("student_assignment__assignment__course")
            .first()
        )
        if own is None:
            raise NotFound
        # #413, SEC-07: guruhdan chiqarilgan talaba natijani ko'radi, lekin javob bera olmaydi.
        user = request.user
        if not isinstance(user, User) or not can_access_course(
            user, own.student_assignment.assignment.course
        ):
            raise PermissionDenied("Siz endi bu kurs guruhida emassiz.")
        try:
            submission = service.answer(
                submission_id, int(request.user.pk or 0), data.validated_data["answers"]
            )
        except Submission.DoesNotExist as exc:
            raise NotFound from exc
        except service.NotAwaitingAnswers:
            return Response(
                {"code": "not_awaiting_answers", "detail": "Bu urinishga javob kutilmayapti."},
                status=status.HTTP_409_CONFLICT,
            )
        except ValueError:
            raise ValidationError({"answers": ["Har savolga bitta variant tanlang."]}) from None
        return Response(_out(submission))
