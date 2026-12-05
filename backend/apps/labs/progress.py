"""Laboratoriyalar progressi (LAB-05, AGR-05, MON-01; #352): talaba va o'qituvchi uchun.

- `GET /api/me/labs/progress` — talabaning har topshiriq bo'yicha holati:
  `not_started` | `in_progress` | `submitted` | `completed` (100 ball). N+1 yo'q.
- `GET /api/sections/{id}/labs/progress` — o'qituvchi o'z guruhi talabalarining bajarilgan soni va
  foizini ko'radi (begona guruh — 404, talaba — 403).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db.models import Count, Max
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsStudent
from apps.grading.models import (
    Assignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Understanding,
)
from apps.labs.models import LabWork
from apps.sections.member_views import STAFF_OR_INSTRUCTOR, _visible_section_id
from apps.sections.models import Membership, Section

STATUS_CHOICES = ("not_started", "in_progress", "submitted", "completed")
FULL_SCORE = Decimal("100")

MyLabProgressResponse = inline_serializer(
    "MyLabProgressResponse",
    {
        "total": serializers.IntegerField(),
        "completed": serializers.IntegerField(),
        "submitted": serializers.IntegerField(),
        "percent": serializers.IntegerField(),
        "items": inline_serializer(
            "LabProgressItemRow",
            {
                "topic_code": serializers.CharField(),
                "assignment_code": serializers.CharField(),
                "title": serializers.CharField(),
                "status": serializers.ChoiceField(choices=STATUS_CHOICES),
                "best_score": serializers.CharField(allow_null=True),
            },
            many=True,
        ),
    },
)

SectionLabProgressResponse = inline_serializer(
    "SectionLabProgressResponse",
    {
        "total": serializers.IntegerField(),
        "students": inline_serializer(
            "SectionStudentProgress",
            {
                "student_id": serializers.IntegerField(),
                "full_name": serializers.CharField(),
                "completed": serializers.IntegerField(),
                "submitted": serializers.IntegerField(),
                "in_progress": serializers.IntegerField(),
                "percent": serializers.IntegerField(),
            },
            many=True,
        ),
    },
)


def _classify(
    has_work: bool, submission_count: int, best_score: Decimal | None
) -> tuple[str, str | None]:
    if best_score is not None and best_score >= FULL_SCORE:
        return "completed", f"{best_score:.2f}"
    if submission_count > 0:
        return "submitted", f"{best_score:.2f}" if best_score is not None else None
    if has_work:
        return "in_progress", None
    return "not_started", None


def student_lab_progress(student: User, section: Section) -> dict[str, Any]:
    """Talabaning barcha amaliy topshiriqlari bo'yicha progress (N+1 yo'q)."""
    assignments = list(
        Assignment.objects.filter(course_id=section.course_id)
        .only("id", "code", "topic_code", "title")
        .order_by("code")
    )
    worked_topics = set(
        LabWork.objects.filter(student=student, section=section).values_list(
            "topic__code", flat=True
        )
    )
    sub_rows = (
        Submission.objects.filter(
            student_assignment__student=student,
            student_assignment__assignment__course_id=section.course_id,
            status=SubmissionStatus.DONE,
        )
        .exclude(policy=SubmissionPolicy.PRACTICE)
        .exclude(understanding=Understanding.PENDING)  # INT-02: javobsiz — hali rasmiy emas
        .values("student_assignment__assignment_id")
        .annotate(best=Max("final_score"), total=Count("id"))
    )
    by_assignment: dict[int, tuple[int, Decimal | None]] = {
        row["student_assignment__assignment_id"]: (row["total"], row["best"]) for row in sub_rows
    }

    items: list[dict[str, Any]] = []
    completed = 0
    submitted = 0
    for assignment in assignments:
        count, best = by_assignment.get(assignment.pk, (0, None))
        status_label, best_str = _classify(assignment.topic_code in worked_topics, count, best)
        if status_label == "completed":
            completed += 1
            submitted += 1
        elif status_label == "submitted":
            submitted += 1
        items.append(
            {
                "topic_code": assignment.topic_code,
                "assignment_code": assignment.code,
                "title": assignment.title,
                "status": status_label,
                "best_score": best_str,
            }
        )
    total = len(assignments)
    percent = round(completed * 100 / total) if total else 0
    return {
        "total": total,
        "completed": completed,
        "submitted": submitted,
        "percent": percent,
        "items": items,
    }


def section_lab_progress(section: Section) -> dict[str, Any]:
    """O'qituvchi uchun guruh talabalarining umumiy laboratoriya progressi (N+1 yo'q)."""
    assignments = list(
        Assignment.objects.filter(course_id=section.course_id).values_list("id", "topic_code")
    )
    total = len(assignments)
    memberships = list(
        Membership.objects.approved()
        .filter(section=section)
        .select_related("student")
        .order_by("student__full_name", "student_id")
    )
    student_ids = [m.student_id for m in memberships]
    worked: dict[int, set[str]] = {sid: set() for sid in student_ids}
    if student_ids:
        for sid, tcode in LabWork.objects.filter(
            section=section, student_id__in=student_ids
        ).values_list("student_id", "topic__code"):
            worked[sid].add(tcode)

    subs: dict[tuple[int, int], tuple[int, Decimal | None]] = {}
    if student_ids and assignments:
        for row in (
            Submission.objects.filter(
                student_assignment__student_id__in=student_ids,
                student_assignment__assignment__course_id=section.course_id,
                status=SubmissionStatus.DONE,
            )
            .exclude(policy=SubmissionPolicy.PRACTICE)
            .exclude(understanding=Understanding.PENDING)  # INT-02: javobsiz — hali rasmiy emas
            .values("student_assignment__student_id", "student_assignment__assignment_id")
            .annotate(best=Max("final_score"), total=Count("id"))
        ):
            key = (row["student_assignment__student_id"], row["student_assignment__assignment_id"])
            subs[key] = (row["total"], row["best"])

    students_out: list[dict[str, Any]] = []
    for m in memberships:
        completed = 0
        submitted = 0
        in_progress = 0
        topics = worked.get(m.student_id, set())
        for aid, tcode in assignments:
            count, best = subs.get((m.student_id, aid), (0, None))
            st, _ = _classify(tcode in topics, count, best)
            if st == "completed":
                completed += 1
                submitted += 1
            elif st == "submitted":
                submitted += 1
            elif st == "in_progress":
                in_progress += 1
        students_out.append(
            {
                "student_id": m.student_id,
                "full_name": m.student.full_name,
                "completed": completed,
                "submitted": submitted,
                "in_progress": in_progress,
                "percent": round(completed * 100 / total) if total else 0,
            }
        )
    return {"total": total, "students": students_out}


class MyLabProgressView(APIView):
    """LAB-05 (#352): talabaning o'z laboratoriyalari progressi (IDOR: faqat o'ziniki)."""

    permission_classes = (IsStudent,)

    @extend_schema(
        responses={200: MyLabProgressResponse},
        summary="Mening laboratoriyalarim progressi",
    )
    def get(self, request: Request) -> Response:
        assert isinstance(request.user, User)  # noqa: S101 — IsStudent kafolatlaydi
        membership = (
            Membership.objects.approved()
            .filter(student=request.user)
            .select_related("section")
            .first()
        )
        if membership is None:
            raise PermissionDenied("Siz hali tasdiqlangan guruh a'zosi emassiz.")
        return Response(student_lab_progress(request.user, membership.section))


class SectionLabProgressView(APIView):
    """LAB-05 (#352): o'qituvchining guruh bo'yicha laboratoriya progressi."""

    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(
        responses={200: SectionLabProgressResponse},
        summary="Guruhning laboratoriyalar progressi (o'qituvchi)",
    )
    def get(self, request: Request, section_id: int) -> Response:
        sid = _visible_section_id(request.user, section_id)
        section = Section.objects.only("id", "course_id").get(pk=sid)
        return Response(section_lab_progress(section))
