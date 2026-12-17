"""Mustaqil topshiriq (AGR-07, ACC-10, #376): shart, topshirish, avtobaholash va tarix.

Mustaqil topshiriq laboratoriya oynasi yopiq bo'lganda ham ochiq (ACC-01). Muddat faqat
`IndependentDeadline` + `independent_policy` orqali tekshiriladi; kechikish jarimasi
ACC-07 bilan bir xil. Talaba kodi faqat mavjud sandbox navbati orqali bajariladi (AGR-03).
"""

from __future__ import annotations

from typing import Any

from django.db.models import Prefetch
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Role, User
from apps.accounts.permissions import STAFF_OR_INSTRUCTOR, IsStudent
from apps.courses.models import Topic
from apps.grading import results, service, variants
from apps.grading.models import (
    Assignment,
    AssignmentStep,
    StudentAssignment,
    Submission,
    TestFile,
    TestKind,
    WorkKind,
)
from apps.grading.views_student import (
    _POLICY,
    CooldownOut,
    LabSubmitThrottle,
    _decimal,
    _no_assignment,
    _out,
    _steps,
    _SubmitIn,
    _topic_assignment,
    assignment_step_fields,
    best_score,
    cooldown_response,
    question_fields,
    render_statement,
    result_out,
    submission_fields,
)
from apps.sections.access import visible_section_id
from apps.sections.models import IndependentDeadline, Membership, Section
from apps.sections.policy import SubmissionStatus, independent_policy
from apps.sections.sequence import Stage, ensure_unlocked
from apps.sections.settings import effective_settings

IndependentOut = inline_serializer(
    "MyIndependentOut",
    {
        "code": serializers.CharField(),
        "title": serializers.CharField(),
        "statement": serializers.CharField(),
        "due_at": serializers.DateTimeField(allow_null=True),
        "policy": serializers.ChoiceField(choices=[s.value for s in SubmissionStatus]),
        "late_penalty_percent": serializers.IntegerField(),
        "steps": inline_serializer("IndependentStepOut", assignment_step_fields(), many=True),
    },
)
IndependentSubmissionOut = inline_serializer("IndependentSubmissionOut", submission_fields())
IndependentSubmissionListOut = inline_serializer(
    "IndependentSubmissionListOut",
    {
        "best_final_score": best_score(),
        "submissions": inline_serializer(
            "IndependentSubmissionItem", submission_fields(), many=True
        ),
    },
)
StudentIndependentSubmissionsOut = inline_serializer(
    "StudentIndependentSubmissionsOut",
    {
        "best_final_score": best_score(),
        "submissions": inline_serializer(
            "StudentIndependentSubmissionItem",
            {
                **submission_fields(),
                "code": serializers.CharField(),
                "result": result_out(),
                "understanding_detail": inline_serializer(
                    "IndependentUnderstandingDetail",
                    {
                        **question_fields(),
                        "answer": serializers.IntegerField(),
                        "chosen": serializers.IntegerField(allow_null=True),
                    },
                    many=True,
                    allow_null=True,
                ),
            },
            many=True,
        ),
    },
)


def _no_independent() -> Response:
    return Response(
        {"code": "no_independent_task", "detail": "Bu mavzuda mustaqil topshiriq yo'q."},
        status=status.HTTP_404_NOT_FOUND,
    )


def _independent_closed() -> Response:
    return Response(
        {"code": "independent_closed", "detail": "Mustaqil topshiriq muddati tugagan."},
        status=status.HTTP_403_FORBIDDEN,
    )


def _student_assignment(user: Any, code: str) -> tuple[User, Section, Assignment | None]:
    if not isinstance(user, User) or user.role != Role.STUDENT:
        raise PermissionDenied
    membership = (
        Membership.objects.approved().filter(student=user).select_related("section__course").first()
    )
    if membership is None:
        raise PermissionDenied("Siz hali tasdiqlangan guruh a'zosi emassiz.")
    section = membership.section
    topic = Topic.objects.filter(course=section.course, code=code).first()
    if topic is not None:
        ensure_unlocked(user, section, topic, Stage.TOPIC)  # ACC-13: ACC-01 ga istisno
        return user, section, _topic_assignment(section, topic)
    assignment = Assignment.objects.filter(course=section.course, code=code).first()
    # #491 (egasining 2026-12-08 qarori A): ACC-01 — mustaqil topshiriq doim ochiq (oyna
    # tekshirilmaydi), lekin zaxira yo'l ham asosiy yo'l kabi mavzu kursda borligini talab qiladi.
    topic = (
        Topic.objects.filter(course=section.course, code=assignment.topic_code).first()
        if assignment is not None
        else None
    )
    if assignment is None or topic is None:
        raise NotFound
    ensure_unlocked(user, section, topic, Stage.TOPIC)
    return user, section, assignment


def _deadline_and_policy(
    section: Section, assignment: Assignment
) -> tuple[IndependentDeadline | None, SubmissionStatus]:
    deadline = IndependentDeadline.objects.filter(
        section=section, assignment=assignment.code
    ).first()
    return deadline, independent_policy(section, deadline, timezone.now())


class MyIndependentView(APIView):
    """Talaba: mustaqil topshiriq sharti, muddati va ko'rinadigan testlari."""

    permission_classes = (IsStudent,)

    @extend_schema(responses={200: IndependentOut}, summary="Mustaqil topshiriq (shart va testlar)")
    def get(self, request: Request, code: str) -> Response:
        student, section, assignment = _student_assignment(request.user, code)
        if assignment is None:
            return _no_assignment()
        steps = list(
            AssignmentStep.objects.filter(assignment=assignment, kind=WorkKind.INDEPENDENT)
            .order_by("order")
            .prefetch_related(
                Prefetch(
                    "tests",
                    queryset=TestFile.objects.filter(kind=TestKind.VISIBLE),
                    to_attr="visible",
                )
            )
        )
        if not steps:
            return _no_independent()
        record = variants.assign(student, assignment)
        deadline, policy = _deadline_and_policy(section, assignment)
        return Response(
            {
                "code": assignment.code,
                "title": assignment.title,
                "statement": render_statement(assignment.independent, record.variant.params),
                "due_at": deadline.due_at if deadline else None,
                "policy": policy.value,
                "late_penalty_percent": effective_settings(section).late_penalty_percent,
                "steps": [
                    {
                        "key": s.key,
                        "title": s.title,
                        "points": s.points,
                        "visible_test": s.visible[0].source if s.visible else None,
                    }
                    for s in steps
                ],
            }
        )


class MyIndependentSubmissionsView(APIView):
    """Talaba: mustaqil topshiriq urinishlari va navbatga topshirish."""

    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (LabSubmitThrottle,)

    @extend_schema(
        responses={200: IndependentSubmissionListOut},
        summary="Mustaqil topshiriq urinishlari (oxirgi 20)",
    )
    def get(self, request: Request, code: str) -> Response:
        student, _, assignment = _student_assignment(request.user, code)
        if assignment is None:
            return _no_assignment()
        if not AssignmentStep.objects.filter(
            assignment=assignment, kind=WorkKind.INDEPENDENT
        ).exists():
            return _no_independent()
        record = StudentAssignment.objects.filter(student=student, assignment=assignment).first()
        rows = (
            Submission.objects.filter(
                student_assignment=record, kind=WorkKind.INDEPENDENT
            ).order_by("-created_at")[:20]
            if record
            else []
        )
        return Response(
            {
                "best_final_score": _decimal(results.best_score(record, WorkKind.INDEPENDENT)),
                "submissions": [_out(s) for s in rows],
            }
        )

    @extend_schema(
        request=_SubmitIn,
        responses={202: IndependentSubmissionOut, 429: CooldownOut},
        summary="Mustaqil topshiriqni topshirish (sandbox navbati)",
    )
    def post(self, request: Request, code: str) -> Response:
        student, section, assignment = _student_assignment(request.user, code)
        if assignment is None:
            return _no_assignment()
        if not AssignmentStep.objects.filter(
            assignment=assignment, kind=WorkKind.INDEPENDENT
        ).exists():
            return _no_independent()
        data = _SubmitIn(data=request.data)
        data.is_valid(raise_exception=True)
        _, policy = _deadline_and_policy(section, assignment)
        if policy == SubmissionStatus.CLOSED:
            return _independent_closed()
        record = variants.assign(student, assignment)
        try:
            submission = service.enqueue(
                record,
                data.validated_data["code"],
                policy=_POLICY[policy],
                penalty_percent=effective_settings(section).late_penalty_percent,
                kind=WorkKind.INDEPENDENT,
            )
        except service.SubmissionPending:
            return Response(
                {"code": "submission_pending", "detail": "Oldingi urinish hali tekshirilmoqda."},
                status=status.HTTP_409_CONFLICT,
            )
        except service.SubmissionCooldown as exc:
            return cooldown_response(exc)
        return Response(_out(submission), status=status.HTTP_202_ACCEPTED)


class StudentIndependentSubmissionsView(APIView):
    """O'qituvchi: o'z guruhidagi talabaning mustaqil topshiriq urinishlari."""

    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(
        responses={200: StudentIndependentSubmissionsOut},
        summary="Talabaning mustaqil topshiriq urinishlari (o'qituvchiga)",
    )
    def get(self, request: Request, section_id: int, code: str, student_id: int) -> Response:
        visible_section_id(request.user, section_id)
        membership = (
            Membership.objects.approved()
            .filter(section_id=section_id, student_id=student_id)
            .select_related("section", "student")
            .first()
        )
        if membership is None:
            raise NotFound
        topic = Topic.objects.filter(course_id=membership.section.course_id, code=code).first()
        assignment = (
            _topic_assignment(membership.section, topic)
            if topic is not None
            else Assignment.objects.filter(
                course_id=membership.section.course_id, code=code
            ).first()
        )
        if assignment is None:
            raise NotFound
        record = (
            StudentAssignment.objects.filter(student_id=student_id, assignment=assignment)
            .select_related("variant")
            .first()
        )
        steps = _steps(assignment.pk, WorkKind.INDEPENDENT)
        rows = (
            Submission.objects.filter(
                student_assignment=record, kind=WorkKind.INDEPENDENT
            ).order_by("-created_at")[:50]
            if record
            else []
        )
        return Response(
            {
                "best_final_score": _decimal(results.best_score(record, WorkKind.INDEPENDENT)),
                "submissions": [
                    {
                        **_out(s),
                        "code": s.code,
                        "result": results.student_result(s, steps),
                        "understanding_detail": None,
                    }
                    for s in rows
                ],
            }
        )
