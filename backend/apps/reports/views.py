"""O'qituvchi hisobotlari API (RPT-01, RPT-02; I5-10 #309, I5-11 #310).

`GET /api/sections/{id}/reports/group.xlsx|pdf` — guruh hisoboti (natijalar, topshiriqlar, faollik);
`GET /api/sections/{id}/students/{student_id}/report.xlsx|pdf` — talaba hisoboti (natija,
topshiriqlar, testlar, faollik). Faqat o'z guruhi yoki admin (`visible_sections`): begona guruh
yoki guruhning tasdiqlangan a'zosi bo'lmagan talaba — 404. Eksport tezligi jurnal bilan
umumiy cheklov (`GRADEBOOK_EXPORT_RATE`).
"""

from __future__ import annotations

from django.http import HttpResponse
from django.utils.translation import gettext as _
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.accounts.permissions import STAFF_OR_INSTRUCTOR
from apps.grading.throttles import GradebookExportThrottle
from apps.reports import pdf, tables
from apps.sections.access import visible_section

XLSX_RESPONSE = {
    (200, tables.XLSX_TYPE): OpenApiResponse(OpenApiTypes.BINARY, description="Excel fayl")
}
PDF_RESPONSE = {(200, pdf.PDF_TYPE): OpenApiResponse(OpenApiTypes.BINARY, description="PDF fayl")}


def _download(data: bytes, filename: str, content_type: str = tables.XLSX_TYPE) -> HttpResponse:
    response = HttpResponse(data, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response["Cache-Control"] = "no-store"
    return response


class GroupReportView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    throttle_classes = (GradebookExportThrottle,)

    @extend_schema(responses=XLSX_RESPONSE, summary="Guruh hisoboti — Excel")
    def get(self, request: Request, section_id: int) -> HttpResponse:
        section = visible_section(request.user, section_id)
        data = tables.to_xlsx(tables.group_report(section))
        return _download(data, f"guruh-{section.pk}.xlsx")


class GroupReportPdfView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    throttle_classes = (GradebookExportThrottle,)

    @extend_schema(responses=PDF_RESPONSE, summary="Guruh hisoboti — PDF")
    def get(self, request: Request, section_id: int) -> HttpResponse:
        section = visible_section(request.user, section_id)
        report = tables.group_report(section)
        title = _("Guruh hisoboti: %(section)s") % {"section": section.name}
        data = pdf.render_tables(title, report, subtitle=section.course.title, landscape_page=True)
        return _download(data, f"guruh-{section.pk}.pdf", pdf.PDF_TYPE)


class StudentReportView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    throttle_classes = (GradebookExportThrottle,)

    @extend_schema(responses=XLSX_RESPONSE, summary="Talaba hisoboti — Excel")
    def get(self, request: Request, section_id: int, student_id: int) -> HttpResponse:
        section = visible_section(request.user, section_id)
        report = tables.student_report(section, student_id)
        if report is None:
            raise NotFound
        return _download(tables.to_xlsx(report), f"talaba-{section.pk}-{student_id}.xlsx")


class StudentReportPdfView(APIView):
    permission_classes = STAFF_OR_INSTRUCTOR
    throttle_classes = (GradebookExportThrottle,)

    @extend_schema(responses=PDF_RESPONSE, summary="Talaba hisoboti — PDF")
    def get(self, request: Request, section_id: int, student_id: int) -> HttpResponse:
        section = visible_section(request.user, section_id)
        report = tables.student_report(section, student_id)
        if report is None:
            raise NotFound
        student_name = str(report[0].rows[0][1] or "")
        title = _("Talaba hisoboti: %(name)s") % {"name": student_name}
        data = pdf.render_tables(
            title,
            report,
            subtitle=f"{section.name} · {section.course.title}",
            landscape_page=False,
        )
        return _download(data, f"talaba-{section.pk}-{student_id}.pdf", pdf.PDF_TYPE)
