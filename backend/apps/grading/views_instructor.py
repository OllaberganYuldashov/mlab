"""O'qituvchining talaba topshirig'i endpoint'lari (AGR-06, ADP-02).

`GET .../students/{id}/submissions` — o'z guruhidagi talabaning urinishlari, kodi va natijasi;
`PUT .../students/{id}/level` — talaba darajasini o'zgartirish (audit bilan).
Begona guruh yoki tasdiqlanmagan talaba — 404 (obyekt darajasidagi ruxsat).
"""

from __future__ import annotations

from typing import Any

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import STAFF_OR_INSTRUCTOR
from apps.courses.models import Topic
from apps.grading import results, variants
from apps.grading.models import (
    Assignment,
    Level,
    LevelSource,
    StudentAssignment,
    Submission,
    WorkKind,
)
from apps.grading.views_student import (
    _decimal,
    _out,
    _steps,
    _topic_assignment,
    best_score,
    question_fields,
    result_out,
    submission_fields,
)
from apps.sections.access import visible_section_id
from apps.sections.models import Membership

StudentSubmissionsOut = inline_serializer(
    "StudentSubmissionsOut",
    {
        "best_final_score": best_score(),
        "submissions": inline_serializer(
            "StudentSubmissionItem",
            {
                **submission_fields(),
                "code": serializers.CharField(),
                "result": result_out(),
                "understanding_detail": inline_serializer(
                    "UnderstandingDetail",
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


def _understanding_detail(
    submission: Submission, record: StudentAssignment | None
) -> list[dict[str, Any]] | None:
    """O'qituvchiga: berilgan savollar, to'g'ri javob va talaba javobi (INT-02)."""
    if record is None:
        return None
    submission.student_assignment = record  # o'sha yozuv — eski (nusxasiz) urinishda so'rovsiz
    asked = submission.asked_questions()  # AGR-05 (#409): talabaga berilgan savollar nusxasi
    if asked is None:
        return None
    answers = submission.answers or []
    return [
        {
            "text": q["text"],
            "options": q["options"],
            "answer": q["answer"],
            "chosen": answers[k] if k < len(answers) else None,
        }
        for k, q in enumerate(asked)
    ]


def _section_student(
    user: Any, section_id: int, code: str, student_id: int
) -> tuple[Membership, Assignment]:
    """O'qituvchining o'z guruhidagi tasdiqlangan talaba va mavzu topshirig'i; aks holda 404."""
    visible_section_id(user, section_id)
    membership = (
        Membership.objects.approved()
        .filter(section_id=section_id, student_id=student_id)
        .select_related("section", "student")
        .first()
    )
    topic = (
        Topic.objects.filter(course_id=membership.section.course_id, code=code).first()
        if membership
        else None
    )
    assignment = _topic_assignment(membership.section, topic) if membership and topic else None
    if membership is None or assignment is None:
        raise NotFound
    return membership, assignment


class StudentSubmissionsView(APIView):
    """O'qituvchi: o'z guruhidagi talabaning urinishlari, kodi va natijasi (AGR-06).

    Begona guruh yoki guruhda tasdiqlanmagan talaba — 404. Yashirin testlar bu yerda ham yashirin.
    """

    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(
        responses={200: StudentSubmissionsOut}, summary="Talabaning urinishlari (o'qituvchiga)"
    )
    def get(self, request: Request, section_id: int, code: str, student_id: int) -> Response:
        _, assignment = _section_student(request.user, section_id, code, student_id)
        record = (
            StudentAssignment.objects.filter(student_id=student_id, assignment=assignment)
            .select_related("variant")
            .first()
        )
        steps = _steps(assignment.pk, WorkKind.LAB)
        rows = (
            Submission.objects.filter(student_assignment=record, kind=WorkKind.LAB).order_by(
                "-created_at"
            )[:50]
            if record
            else []
        )
        return Response(
            {
                "best_final_score": _decimal(results.best_score(record)),
                "submissions": [
                    {
                        **_out(s),
                        "code": s.code,
                        "result": results.student_result(s, steps),
                        "understanding_detail": _understanding_detail(s, record),
                    }
                    for s in rows
                ],
            }
        )


class _LevelIn(serializers.Serializer[dict[str, Any]]):
    level = serializers.ChoiceField(choices=Level.values)


LevelOut = inline_serializer(
    "StudentLevelOut",
    {
        "level": serializers.ChoiceField(choices=Level.values),
        "level_source": serializers.ChoiceField(choices=LevelSource.values),
        "changed": serializers.BooleanField(),
    },
)


class StudentLevelView(APIView):
    """ADP-02: o'qituvchi o'z guruhidagi talabaning topshiriq darajasini o'zgartiradi (audit bilan).

    Yangi daraja — yangi variant. Ochiq urinish bo'lsa 409 `submission_pending`.
    """

    permission_classes = STAFF_OR_INSTRUCTOR
    parser_classes = (JSONParser,)

    @extend_schema(
        request=_LevelIn, responses={200: LevelOut}, summary="Talaba darajasini o'zgartirish"
    )
    def put(self, request: Request, section_id: int, code: str, student_id: int) -> Response:
        membership, assignment = _section_student(request.user, section_id, code, student_id)
        data = _LevelIn(data=request.data)
        data.is_valid(raise_exception=True)
        assert isinstance(request.user, User)  # STAFF_OR_INSTRUCTOR kafolatlaydi  # noqa: S101
        try:
            record, changed = variants.set_level(
                membership.student, assignment, data.validated_data["level"], request.user
            )
        except variants.LevelLocked:
            return Response(
                {
                    "code": "submission_pending",
                    "detail": "Talabaning urinishi tekshirilmoqda — keyinroq o'zgartiring.",
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(
            {"level": record.level, "level_source": record.level_source, "changed": changed}
        )
