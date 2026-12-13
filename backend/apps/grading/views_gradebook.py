"""Baholash jurnali API (GRD-04; I5-05, #304). Hisob — `apps.grading.gradebook`.

`GET /api/sections/{id}/gradebook` — guruh x topshiriqlar (JSON, sahifalangan);
`GET /api/sections/{id}/gradebook.xlsx` — shu filtrlar bilan butun jadval Excel'da.
Filtrlar: `topic` (mavzu kodi, masalan `M03`), `status` (`missing`, `pending`, `confirmed`,
`unconfirmed`). Faqat o'z guruhi yoki admin (`visible_sections`); begona guruh — 404 (FIO va
Hemis ID faqat o'z guruhi uchun chiqadi). Ballar satr ("72.50") — Decimal aniqligi saqlanadi.
"""

from __future__ import annotations

from typing import Any

from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.certificates import service as cert_service
from apps.grading import gradebook
from apps.sections.access import visible_sections
from apps.sections.member_views import STAFF_OR_INSTRUCTOR
from apps.sections.models import Section
from config.api import UserSettingThrottle

MAX_PAGE_SIZE = 100
DEFAULT_PAGE_SIZE = 50


class FiltersIn(serializers.Serializer[dict[str, Any]]):
    topic = serializers.RegexField(r"^M[0-9]{2}$", required=False)
    status = serializers.ChoiceField(choices=gradebook.ROW_STATUSES, required=False)
    page = serializers.IntegerField(min_value=1, required=False, default=1)
    page_size = serializers.IntegerField(
        min_value=1, max_value=MAX_PAGE_SIZE, required=False, default=DEFAULT_PAGE_SIZE
    )


FILTER_PARAMS = [
    OpenApiParameter("topic", str, required=False, description="Mavzu kodi, masalan M03"),
    OpenApiParameter("status", str, required=False, enum=list(gradebook.ROW_STATUSES)),
]


class CellOut(serializers.Serializer[Any]):
    score = serializers.CharField(allow_null=True)
    status = serializers.ChoiceField(choices=["graded", "pending", "missing"])
    late = serializers.BooleanField()


class ColumnOut(serializers.Serializer[Any]):
    key = serializers.CharField()
    assignment = serializers.CharField()
    kind = serializers.CharField()
    topic = serializers.CharField()
    title = serializers.CharField()


class StudentOut(serializers.Serializer[Any]):
    id = serializers.IntegerField()
    full_name = serializers.CharField()
    hemis_id = serializers.CharField()


class RowOut(serializers.Serializer[Any]):
    student = StudentOut()
    cells = serializers.DictField(child=CellOut())
    components = serializers.DictField(child=serializers.CharField())
    recommended = serializers.CharField()
    total = serializers.CharField()
    confirmed = serializers.BooleanField()
    certificate_warning = serializers.ChoiceField(
        choices=[cert_service.BELOW_THRESHOLD],
        allow_null=True,
        help_text="GRD-07 (#560): faol sertifikat bor, tasdiqlangan baho 90 dan past.",
    )


class GradebookOut(serializers.Serializer[Any]):
    columns = ColumnOut(many=True)
    count = serializers.IntegerField()
    page = serializers.IntegerField()
    num_pages = serializers.IntegerField()
    results = RowOut(many=True)


class GradebookExportThrottle(UserSettingThrottle):
    """Excel eksport (jurnal va hisobotlar, RPT-01) — o'qituvchi bo'yicha umumiy cheklov."""

    scope = "gradebook-export"
    setting_name = "GRADEBOOK_EXPORT_RATE"


def _section(request: Request, section_id: int) -> Section:
    section = (
        visible_sections(request.user)  # type: ignore[arg-type]
        .select_related("course")
        .filter(pk=section_id)
        .first()
    )
    if section is None:
        raise NotFound
    return section


def _filters(request: Request) -> dict[str, Any]:
    payload = FiltersIn(data=request.query_params)
    payload.is_valid(raise_exception=True)
    return dict(payload.validated_data)


class GradebookView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR

    @extend_schema(
        parameters=[
            *FILTER_PARAMS,
            OpenApiParameter("page", int, required=False),
            OpenApiParameter("page_size", int, required=False),
        ],
        responses={200: GradebookOut},
        summary="Baholash jurnali (guruh x topshiriqlar)",
    )
    def get(self, request: Request, section_id: int) -> Response:
        section = _section(request, section_id)
        f = _filters(request)
        rows = gradebook.build(section, topic=f.get("topic"), status=f.get("status"))
        size = f["page_size"]
        num_pages = max((len(rows) + size - 1) // size, 1)
        page = f["page"]
        if page > num_pages:
            raise NotFound
        chunk = rows[(page - 1) * size : page * size]
        return Response(
            {
                "columns": [
                    gradebook.column_payload(c) for c in gradebook.columns(section, f.get("topic"))
                ],
                "count": len(rows),
                "page": page,
                "num_pages": num_pages,
                "results": [gradebook.row_payload(r) for r in chunk],
            }
        )


class GradebookExportView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    throttle_classes = (GradebookExportThrottle,)

    @extend_schema(
        parameters=FILTER_PARAMS,
        responses={
            (200, gradebook.XLSX_TYPE): OpenApiResponse(
                OpenApiTypes.BINARY, description="Excel fayl"
            )
        },
        summary="Baholash jurnali — Excel eksport",
    )
    def get(self, request: Request, section_id: int) -> HttpResponse:
        section = _section(request, section_id)
        f = _filters(request)
        topic = f.get("topic")
        rows = gradebook.build(section, topic=topic, status=f.get("status"))
        data = gradebook.to_xlsx(section, gradebook.columns(section, topic), rows)
        response = HttpResponse(data, content_type=gradebook.XLSX_TYPE)
        response["Content-Disposition"] = f'attachment; filename="jurnal-{section.pk}.xlsx"'
        response["Cache-Control"] = "no-store"
        return response
