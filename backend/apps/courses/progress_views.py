"""Ma'ruza progressi API (CNT-12, #570): `POST /api/course/topics/{code}/lecture/progress`.

Faqat tasdiqlangan talaba (`IsStudent` + kursga ruxsat — aks holda 403); mavzu yoki ma'ruza yo'q —
404. Yozuv faqat so'rov egasiniki (tanadagi ID'lar o'qilmaydi). Mantiq — `apps.courses.progress`.
"""

from __future__ import annotations

from typing import Any

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import JSONParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsStudent
from apps.courses import progress
from apps.courses.models import LectureStep, Topic
from apps.courses.views import _course_for
from apps.sections.access import ensure_topic_unlocked
from apps.sections.sequence import Stage
from config.api import UserSettingThrottle


class LectureProgressThrottle(UserSettingThrottle):
    """Talaba bo'yicha: har qadam almashishi bitta so'rov."""

    scope = "lecture-progress"
    setting_name = "LECTURE_PROGRESS_RATE"


class LectureProgressIn(serializers.Serializer[dict[str, Any]]):
    step = serializers.IntegerField(min_value=1, max_value=32767)

    def to_internal_value(self, data: Any) -> dict[str, Any]:
        # 1.5 yoki "2" kabi qiymatlar qabul qilinmaydi — faqat butun JSON son.
        raw = data.get("step") if isinstance(data, dict) else None
        if isinstance(raw, bool) or not isinstance(raw, int):
            raise ValidationError({"step": ["Butun son kerak."]})
        value: dict[str, Any] = super().to_internal_value(data)
        return value


LectureProgressOut = inline_serializer(
    "LectureProgressOut",
    {
        "step": serializers.IntegerField(),
        "total": serializers.IntegerField(),
        "completed": serializers.BooleanField(),
    },
)


class LectureProgressView(APIView):
    permission_classes = (IsStudent,)
    parser_classes = (JSONParser,)
    throttle_classes = (LectureProgressThrottle,)

    @extend_schema(
        request=LectureProgressIn,
        responses={200: LectureProgressOut},
        summary="Ma'ruzaning ko'rilgan qadami (CNT-12)",
    )
    def post(self, request: Request, code: str) -> Response:
        course = _course_for(request.user)
        student = request.user
        assert isinstance(student, User)  # IsStudent va _course_for kafolatlaydi  # noqa: S101
        topic = Topic.objects.filter(course=course, code=code).select_related("lecture").first()
        lecture = getattr(topic, "lecture", None) if topic else None
        if topic is None or lecture is None:
            raise NotFound
        ensure_topic_unlocked(student, topic, Stage.TOPIC)  # ACC-13
        data = LectureProgressIn(data=request.data)
        data.is_valid(raise_exception=True)
        step: int = data.validated_data["step"]
        total = LectureStep.objects.filter(lecture=lecture).count()
        if step > total:
            raise ValidationError({"step": [f"Ma'ruzada {total} ta qadam bor."]})
        row = progress.record_lecture_step(student, topic, step, total=total)
        return Response(
            {"step": row.max_step, "total": total, "completed": row.completed_at is not None}
        )
