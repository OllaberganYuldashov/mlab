from django.urls import URLPattern, path

from apps.reports import views

urlpatterns: list[URLPattern] = [
    path(
        "sections/<int:section_id>/reports/group.xlsx",
        views.GroupReportView.as_view(),
        name="section-group-report",
    ),
    path(
        "sections/<int:section_id>/students/<int:student_id>/report.xlsx",
        views.StudentReportView.as_view(),
        name="section-student-report",
    ),
]
