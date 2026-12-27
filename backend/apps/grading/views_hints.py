"""LAB-13 (#722): maslahatlar API (talaba).

- `GET /api/labs/{mavzu}/hints[?kind=independent]` — har qadamda ochilgan maslahatlar, keyingisi
  qachon ochilishi va (ochilgan bo'lsa) o'xshash namuna. Namuna xato orqali birinchi marta
  ko'rsatilsa, shu so'rovda yozib qo'yiladi (#765; idempotent);
- `POST /api/labs/{mavzu}/steps/{qadam}/hints[?kind=independent]` — keyingisini ochadi.

Yozuv faqat so'rov egasiniki (`StudentAssignment` — `request.user` bo'yicha, IDOR yo'q). Nazorat
rejimida — 403 `hints_proctored`; laboratoriya yopiq — 403 `lab_closed` (mustaqil topshiriq oynaga
bog'liq emas, ACC-10). Shart bajarilmagan — 409 `hint_locked`, hammasi ochilgan — 409
`hints_exhausted`. Qoidalar — `apps.grading.hints`.
"""

from __future__ import annotations

from collections import defaultdict

from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsStudent
from apps.courses.models import Topic
from apps.grading import hints, variants
from apps.grading.models import AssignmentStep, HintUse, StudentAssignment, WorkKind
from apps.grading.views_student import _lab_closed, _no_assignment, _topic_assignment
from apps.monitoring import realtime
from apps.sections.access import approved_membership_topic
from apps.sections.models import AccessWindow, Section
from apps.sections.policy import SubmissionStatus, submission_policy
from config.api import UserSettingThrottle, inline_factory

KIND = OpenApiParameter(
    "kind", str, required=False, enum=WorkKind.values, description="Ish turi (default: lab)"
)

_hint = inline_factory(
    "OpenedHint", {"level": serializers.IntegerField(), "text": serializers.CharField()}
)
_next = inline_factory(
    "NextHint",
    {
        "level": serializers.IntegerField(),
        "available": serializers.BooleanField(),
        "available_at": serializers.DateTimeField(allow_null=True),
        "errors_left": serializers.IntegerField(
            help_text="Shuncha yangi xatodan keyin vaqtni kutmasdan ochiladi"
        ),
    },
)
_example = inline_factory(
    "HintExample", {"code": serializers.CharField(), "explain": serializers.CharField()}
)
_step = inline_factory(
    "StepHints",
    {
        "key": serializers.CharField(),
        "total": serializers.IntegerField(help_text="0 — bu qadamda maslahat yo'q"),
        "opened": _hint(many=True),
        "next": _next(allow_null=True),
        "has_example": serializers.BooleanField(),
        "example": _example(allow_null=True),
    },
)
HintsOut = inline_factory("LabHints", {"steps": _step(many=True)})
HintErrorOut = inline_factory(
    "HintError",
    {
        "code": serializers.CharField(),
        "detail": serializers.CharField(),
        "next": _next(required=False),
    },
)


class HintThrottle(UserSettingThrottle):
    """Ochish — yozuv va o'qituvchi paneliga xabar; faollik bilan bir xil stavka, alohida sanoq."""

    scope = "lab-hints"
    setting_name = "LAB_ACTIVITY_RATE"
    methods = ("POST",)


def _kind(request: Request) -> WorkKind:
    raw = request.query_params.get("kind", WorkKind.LAB.value)
    if raw not in WorkKind.values:
        raise ValidationError({"kind": ["lab yoki independent."]})
    return WorkKind(raw)


def _denied(section: Section, topic: Topic, kind: WorkKind) -> Response | None:
    if AccessWindow.objects.filter(section=section, topic=topic, proctored=True).exists():
        return Response(
            {"code": "hints_proctored", "detail": "Nazorat rejimida maslahatlar yopiq."},
            status=status.HTTP_403_FORBIDDEN,
        )
    if (
        kind == WorkKind.LAB
        and submission_policy(section, topic, timezone.now()) == SubmissionStatus.CLOSED
    ):
        return _lab_closed()
    return None


def _errors(student: User, section: Section, topic: Topic, key: str) -> int:
    """Faqat talaba hozir turgan qadamning xatolari; boshqa qadamda — faqat vaqt sharti."""
    current, errors = hints.step_errors(student.pk, section, topic.code)
    return errors if current == key else 0


class MyHintsView(APIView):
    permission_classes = (IsStudent,)

    @extend_schema(
        parameters=[KIND], responses={200: HintsOut()}, summary="Maslahatlar holati (LAB-13)"
    )
    def get(self, request: Request, code: str) -> Response:
        student, section, topic = approved_membership_topic(request.user, code)
        kind = _kind(request)
        if (denied := _denied(section, topic, kind)) is not None:
            return denied
        assignment = _topic_assignment(section, topic)
        if assignment is None:
            return _no_assignment()
        uses: dict[str, list[HintUse]] = defaultdict(list)
        for use in HintUse.objects.filter(
            student_assignment__student=student,
            student_assignment__assignment=assignment,
            kind=kind,
        ).order_by("level"):
            uses[use.step_key].append(use)
        current, errors = hints.step_errors(student.pk, section, topic.code)
        now = timezone.now()
        kept = hints.kept_examples(student.pk, assignment.pk, kind)
        steps = AssignmentStep.objects.filter(assignment=assignment, kind=kind).order_by("order")
        body = []
        for step in steps:
            on_step = errors if step.key == current else 0
            if step.key not in kept and hints.example_earned(step, on_step):
                hints.keep_example(variants.assign(student, assignment), step)
            body.append(hints.state(step, uses[step.key], on_step, now, kept=step.key in kept))
        return Response({"steps": body})


class OpenHintView(APIView):
    permission_classes = (IsStudent,)
    throttle_classes = (HintThrottle,)

    @extend_schema(
        request=None,
        parameters=[KIND],
        responses={200: _step(), 403: HintErrorOut(), 409: HintErrorOut()},
        summary="Keyingi maslahatni ochish (LAB-13)",
    )
    def post(self, request: Request, code: str, key: str) -> Response:
        student, section, topic = approved_membership_topic(request.user, code)
        kind = _kind(request)
        if (denied := _denied(section, topic, kind)) is not None:
            return denied
        assignment = _topic_assignment(section, topic)
        if assignment is None:
            return _no_assignment()
        step = AssignmentStep.objects.filter(assignment=assignment, kind=kind, key=key).first()
        if step is None or not step.hints:
            raise NotFound("Bu qadamda maslahat yo'q.")
        record: StudentAssignment = variants.assign(student, assignment)
        errors = _errors(student, section, topic, key)
        now = timezone.now()
        try:
            uses = hints.open_next(record, step, errors, now)
        except hints.HintLocked as exc:
            return Response(
                {
                    "code": "hint_locked",
                    "detail": "Keyingi maslahat hali ochilmagan. Avval o'zingiz urinib ko'ring.",
                    "next": {
                        "level": exc.next.level,
                        "available": False,
                        "available_at": exc.next.available_at,
                        "errors_left": exc.next.errors_left,
                    },
                },
                status=status.HTTP_409_CONFLICT,
            )
        except hints.HintsExhausted:
            return Response(
                {"code": "hints_exhausted", "detail": "Barcha maslahatlar ochilgan."},
                status=status.HTTP_409_CONFLICT,
            )
        realtime.publish_student(section, topic, student.pk)  # MON-02: "maslahat: n/3"
        kept = key in hints.kept_examples(student.pk, assignment.pk, kind)
        if not kept and hints.example_earned(step, errors):
            hints.keep_example(record, step)
        return Response(hints.state(step, uses, errors, now, kept=kept))
