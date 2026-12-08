"""O'qituvchi hisobotlari API (RPT-01; I5-10, #309). Jadvallar — `apps.reports.tables`.

`GET /api/sections/{id}/reports/group.xlsx` — guruh hisoboti (natijalar, topshiriqlar, faollik);
`GET /api/sections/{id}/students/{student_id}/report.xlsx` — talaba hisoboti (natija,
topshiriqlar, testlar, faollik). Faqat o'z guruhi yoki admin (`visible_sections`): begona guruh
yoki guruhning tasdiqlangan a'zosi bo'lmagan talaba — 404. Excel eksport tezligi jurnal bilan
umumiy cheklov (`GRADEBOOK_EXPORT_RATE`).
"""

from __future__ import annotations

from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.grading.views_gradebook import GradebookExportThrottle, _section
from apps.reports import tables
from apps.sections.member_views import STAFF_OR_INSTRUCTOR

XLSX_RESPONSE = {
    (200, tables.XLSX_TYPE): OpenApiResponse(OpenApiTypes.BINARY, description="Excel fayl")
}


def _download(data: bytes, filename: str) -> HttpResponse:
    response = HttpResponse(data, content_type=tables.XLSX_TYPE)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response["Cache-Control"] = "no-store"
    return response


class GroupReportView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    throttle_classes = (GradebookExportThrottle,)

    @extend_schema(responses=XLSX_RESPONSE, summary="Guruh hisoboti — Excel")
    def get(self, request: Request, section_id: int) -> HttpResponse:
        section = _section(request, section_id)
        data = tables.to_xlsx(tables.group_report(section))
        return _download(data, f"guruh-{section.pk}.xlsx")


class StudentReportView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    throttle_classes = (GradebookExportThrottle,)

    @extend_schema(responses=XLSX_RESPONSE, summary="Talaba hisoboti — Excel")
    def get(self, request: Request, section_id: int, student_id: int) -> HttpResponse:
        section = _section(request, section_id)
        report = tables.student_report(section, student_id)
        if report is None:
            raise NotFound
        return _download(tables.to_xlsx(report), f"talaba-{section.pk}-{student_id}.xlsx")
