"""100 ballik yakuniy natija API (GRD-01, GRD-03; I5-02, I5-04). Hisob - `apps.grading.final`.

Talaba: `GET /api/me/score` - o'z tasdiqlangan guruhi kursi bo'yicha (a'zo emas - 403).
O'qituvchi: `GET/PUT /api/sections/{id}/students/{student_id}/score` - faqat o'z guruhi yoki admin
(begona guruh - 404), talaba shu guruhning tasdiqlangan a'zosi bo'lishi shart (aks holda 404).
PUT tavsiya ballni tasdiqlaydi yoki sabab bilan o'zgartiradi va audit jurnaliga yozadi (ADM-02).
Parallel tasdiqlashlar talaba qatori qulfi bilan navbatlanadi (#561). O'qituvchi javobida
`certificate_warning` (#560): faol sertifikat bor, tasdiqlangan baho 90 dan past.
Ballar satr ("72.50"): Decimal aniqligi saqlanadi (float yo'q).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db import transaction
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsStudent
from apps.audit import record
from apps.audit.models import Action
from apps.certificates import service as cert_service
from apps.grading import final
from apps.grading.models import FinalGrade
from apps.sections.member_views import STAFF_OR_INSTRUCTOR, _visible_section_id
from apps.sections.models import Membership
from config.api import UserSettingThrottle, api_datetime


def _points() -> serializers.DecimalField:
    """#414: har maydonga yangi obyekt (umumiy Field'ni drf-spectacular tashlab yuboradi)."""
    return serializers.DecimalField(max_digits=5, decimal_places=2)


class ConfirmedFinalScoreSerializer(serializers.Serializer[dict[str, Any]]):
    score = _points()
    recommended = _points()
    overridden = serializers.BooleanField()
    reason = serializers.CharField()
    confirmed_by = serializers.CharField()
    confirmed_at = serializers.DateTimeField()


class FinalScoreComponentSerializer(serializers.Serializer[dict[str, Any]]):
    """Bitta klass — `FinalScore` va `StaffFinalScore` bir xil komponentni ishlatadi (#560)."""

    key = serializers.ChoiceField(choices=list(final.ORDER))
    weight = serializers.IntegerField()
    percent = _points()
    points = _points()
    available = serializers.BooleanField()


def _score_fields() -> dict[str, serializers.Field[Any, Any, Any, Any]]:
    return {
        "total": _points(),
        "recommended": _points(),
        "max": serializers.IntegerField(),
        "components": serializers.ListField(child=FinalScoreComponentSerializer()),
        "confirmed": ConfirmedFinalScoreSerializer(allow_null=True),
    }


ScoreOut = inline_serializer("FinalScore", _score_fields())

# GRD-07 (#560): o'qituvchiga — faol sertifikat bor, tasdiqlangan baho < 90 bo'lsa ogohlantirish.
StaffScoreOut = inline_serializer(
    "StaffFinalScore",
    {
        **_score_fields(),
        "certificate_warning": serializers.ChoiceField(
            choices=[cert_service.BELOW_THRESHOLD], allow_null=True
        ),
    },
)


class ConfirmScoreIn(serializers.Serializer[dict[str, Any]]):
    score = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal("0.00"),
        max_value=Decimal("100.00"),
        required=False,
        allow_null=True,
    )
    reason = serializers.CharField(
        max_length=500, required=False, allow_blank=True, trim_whitespace=True, default=""
    )


class GradeConfirmThrottle(UserSettingThrottle):
    """GRD-03: baho tasdiqlash/o'zgartirish tezlik cheklovi (o'qituvchi bo'yicha, faqat PUT)."""

    scope = "grade-confirm"
    setting_name = "GRADE_CONFIRM_RATE"
    methods = ("PUT",)


def score_payload(score: final.FinalScore) -> dict[str, Any]:
    confirmed = None
    if score.confirmed is not None:
        c = score.confirmed
        confirmed = {
            "score": f"{c.score:.2f}",
            "recommended": f"{c.recommended:.2f}",
            "overridden": c.overridden,
            "reason": c.reason,
            "confirmed_by": c.confirmed_by,
            "confirmed_at": api_datetime(c.confirmed_at),
        }
    return {
        "total": f"{score.total:.2f}",
        "recommended": f"{score.recommended:.2f}",
        "max": 100,
        "components": [
            {
                "key": c.key,
                "weight": c.weight,
                "percent": f"{c.percent:.2f}",
                "points": f"{c.points:.2f}",
                "available": c.available,
            }
            for c in score.components
        ],
        "confirmed": confirmed,
    }


def _approved_membership(actor: Any, section_id: int, student_id: int) -> Membership:
    _visible_section_id(actor, section_id)
    membership = (
        Membership.objects.approved()
        .filter(section_id=section_id, student_id=student_id)
        .select_related("section__course", "student")
        .first()
    )
    if membership is None:
        raise NotFound
    return membership


def _grade_snapshot(grade: FinalGrade) -> dict[str, Any]:
    return {
        "confirmed_score": f"{grade.confirmed_score:.2f}",
        "recommended_score": f"{grade.recommended_score:.2f}",
        "overridden": grade.confirmed_score != grade.recommended_score,
        "reason": grade.reason,
    }


def _staff_payload(membership: Membership) -> dict[str, Any]:
    course = membership.section.course
    return {
        **score_payload(final.compute(membership.student, course)),
        "certificate_warning": cert_service.certificate_warning(course.pk, membership.student_id),
    }


class MyScoreView(APIView):
    permission_classes = (IsStudent,)

    @extend_schema(responses={200: ScoreOut}, summary="Mening yakuniy (tavsiya) ballim")
    def get(self, request: Request) -> Response:
        student = request.user
        assert isinstance(student, User)  # IsStudent kafolatlaydi  # noqa: S101
        membership = (
            Membership.objects.approved()
            .filter(student=student)
            .select_related("section__course")
            .first()
        )
        if membership is None:
            raise PermissionDenied("Siz hali tasdiqlangan guruh a'zosi emassiz.")
        return Response(score_payload(final.compute(student, membership.section.course)))


class StudentScoreView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    parser_classes = (JSONParser,)
    throttle_classes = (GradeConfirmThrottle,)

    @extend_schema(responses={200: StaffScoreOut}, summary="Talabaning yakuniy (tavsiya) bali")
    def get(self, request: Request, section_id: int, student_id: int) -> Response:
        membership = _approved_membership(request.user, section_id, student_id)
        return Response(_staff_payload(membership))

    @extend_schema(
        request=ConfirmScoreIn,
        responses={200: StaffScoreOut},
        summary="Tavsiya ballni tasdiqlash yoki sabab bilan o'zgartirish (GRD-03)",
    )
    def put(self, request: Request, section_id: int, student_id: int) -> Response:
        membership = _approved_membership(request.user, section_id, student_id)
        data = ConfirmScoreIn(data=request.data)
        data.is_valid(raise_exception=True)
        raw_score: Decimal | None = data.validated_data.get("score")
        reason: str = data.validated_data.get("reason", "")
        actor = request.user
        assert isinstance(actor, User)  # STAFF_OR_INSTRUCTOR kafolatlaydi  # noqa: S101
        with transaction.atomic():
            # #561: talaba qatori qulfi — parallel birinchi tasdiqlashlar navbat bilan o'tadi
            # (aks holda ikkalasi ham FinalGrade topmaydi va create IntegrityError → 500 beradi).
            User.objects.select_for_update(no_key=True).filter(pk=membership.student_id).first()
            computed = final.compute(membership.student, membership.section.course)
            rec = computed.recommended
            new_score = rec if raw_score is None else raw_score.quantize(final.CENT)
            if new_score != rec and not reason:
                raise ValidationError(
                    {"reason": ["Ballni o'zgartirish uchun sabab kiritish majburiy."]}
                )
            existing = (
                FinalGrade.objects.select_for_update()
                .filter(student=membership.student, course=membership.section.course)
                .first()
            )
            before = _grade_snapshot(existing) if existing is not None else {}
            if existing is None:
                grade = FinalGrade.objects.create(
                    student=membership.student,
                    course=membership.section.course,
                    section=membership.section,
                    recommended_score=rec,
                    confirmed_score=new_score,
                    reason=reason,
                    confirmed_by=actor,
                )
            else:
                existing.section = membership.section
                existing.recommended_score = rec
                existing.confirmed_score = new_score
                existing.reason = reason
                existing.confirmed_by = actor
                existing.save(
                    update_fields=[
                        "section",
                        "recommended_score",
                        "confirmed_score",
                        "reason",
                        "confirmed_by",
                        "confirmed_at",
                    ]
                )
                grade = existing
            record(
                Action.GRADE_CHANGED,
                actor=actor,
                target=grade,
                before=before,
                after={
                    **_grade_snapshot(grade),
                    "section_id": section_id,
                    "student_id": student_id,
                },
            )
        return Response(_staff_payload(membership))
