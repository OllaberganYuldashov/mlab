"""O'qituvchining ko'rib chiqish rejimi (AGR-10, #649): lab'ni talaba kabi ochish va topshirish.

`GET  /api/sections/{id}/preview/labs/{mavzu}/assignment` — shart va ko'rinadigan testlar;
`GET|POST .../submissions` — urinishlar va topshirish; `GET .../submissions/{sid}` — natija.

- Faqat guruh egasi o'qituvchi yoki admin (`visible_section`); boshqalar — 404/403 (IDOR).
- Yozuv o'qituvchining o'zida (`StudentAssignment.preview`), variant `variants.assign` bilan.
- Lab oynasi (ACC-02) va nazorat rejimi cheklamaydi; urinishlar `practice` siyosati bilan — rasmiy
  ballga, jurnalga, faollikka va monitoringga tushmaydi. Navbat, throttle va cooldown — talabaniki
  bilan bir xil. Yashirin testlar tarkibi javobga kirmaydi (AGR-05) — talaba bilan umumiy
  funksiyalar.
"""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import STAFF_OR_INSTRUCTOR
from apps.courses.models import Topic
from apps.grading import variants
from apps.grading.models import Assignment, StudentAssignment, Submission, SubmissionPolicy
from apps.grading.views_student import (
    AssignmentOut,
    CooldownOut,
    LabSubmitThrottle,
    SubmissionDetailOut,
    SubmissionListOut,
    SubmissionOut,
    _no_assignment,
    _SubmitIn,
    _topic_assignment,
    assignment_payload,
    submission_detail,
    submissions_payload,
    submit,
)
from apps.sections.access import visible_section


def _assignment(request: Request, section_id: int, code: str) -> Assignment | None:
    """Ko'rinadigan guruh kursidagi mavzu topshirig'i; guruh yoki mavzu yo'q — 404."""
    section = visible_section(request.user, section_id)
    topic = Topic.objects.filter(course_id=section.course_id, code=code).first()
    if topic is None:
        raise NotFound
    return _topic_assignment(section, topic)


def _user(request: Request) -> User:
    user = request.user
    assert isinstance(user, User)  # STAFF_OR_INSTRUCTOR kafolatlaydi  # noqa: S101
    return user


def _conflict() -> Response:
    return Response(
        {
            "code": "preview_unavailable",
            "detail": (
                "Bu hisobda shu topshiriqning talaba yozuvi bor — ko'rib chiqish mumkin emas."
            ),
        },
        status=status.HTTP_409_CONFLICT,
    )


class PreviewAssignmentView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(
        responses={200: AssignmentOut}, summary="Ko'rib chiqish: lab sharti (talaba kabi, AGR-10)"
    )
    def get(self, request: Request, section_id: int, code: str) -> Response:
        assignment = _assignment(request, section_id, code)
        if assignment is None:
            return _no_assignment()
        try:
            record = variants.assign(_user(request), assignment, preview=True)
        except variants.PreviewConflict:
            return _conflict()
        return Response(assignment_payload(record, assignment))


class PreviewSubmissionsView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    parser_classes = (JSONParser,)
    throttle_classes = (LabSubmitThrottle,)

    @extend_schema(
        responses={200: SubmissionListOut},
        summary="Ko'rib chiqish: urinishlar (oxirgi 20)",
        operation_id="sections_preview_labs_submissions_list",
    )
    def get(self, request: Request, section_id: int, code: str) -> Response:
        assignment = _assignment(request, section_id, code)
        if assignment is None:
            return _no_assignment()
        record = StudentAssignment.objects.filter(
            student=_user(request), assignment=assignment, preview=True
        ).first()
        return Response(submissions_payload(record))

    @extend_schema(
        request=_SubmitIn,
        responses={202: SubmissionOut, 429: CooldownOut},
        summary="Ko'rib chiqish: topshirish (mashq sifatida, sandbox'da)",
    )
    def post(self, request: Request, section_id: int, code: str) -> Response:
        assignment = _assignment(request, section_id, code)
        data = _SubmitIn(data=request.data)
        data.is_valid(raise_exception=True)
        if assignment is None:
            return _no_assignment()
        try:
            record = variants.assign(_user(request), assignment, preview=True)
        except variants.PreviewConflict:
            return _conflict()
        return submit(
            record, data.validated_data["code"], policy=SubmissionPolicy.PRACTICE, penalty_percent=0
        )


class PreviewSubmissionView(APIView):
    """Faqat o'zining preview urinishi; talabaniki yoki begona — 404."""

    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(
        responses={200: SubmissionDetailOut},
        summary="Ko'rib chiqish: urinish holati va natijasi",
        operation_id="sections_preview_labs_submission_retrieve",
    )
    def get(self, request: Request, section_id: int, code: str, submission_id: int) -> Response:
        assignment = _assignment(request, section_id, code)
        submission = (
            Submission.objects.filter(
                pk=submission_id,
                student_assignment__student_id=_user(request).pk,
                student_assignment__preview=True,
                student_assignment__assignment=assignment,
            )
            .select_related("student_assignment__variant")
            .first()
            if assignment is not None
            else None
        )
        if submission is None:
            raise NotFound
        return Response(submission_detail(submission))
