from django.urls import URLPattern, path

from apps.reports import views, views_card, views_my_data, views_progress

urlpatterns: list[URLPattern] = [
    path("me/data", views_my_data.MyDataView.as_view(), name="my-data"),
    path("me/progress", views_progress.MyProgressView.as_view(), name="my-progress"),
    path(
        "sections/<int:section_id>/reports/group.xlsx",
        views.GroupReportView.as_view(),
        name="section-group-report",
    ),
    path(
        "sections/<int:section_id>/reports/group.pdf",
        views.GroupReportPdfView.as_view(),
        name="section-group-report-pdf",
    ),
    path(
        "sections/<int:section_id>/students/<int:student_id>/report.xlsx",
        views.StudentReportView.as_view(),
        name="section-student-report",
    ),
    path(
        "sections/<int:section_id>/students/<int:student_id>/report.pdf",
        views.StudentReportPdfView.as_view(),
        name="section-student-report-pdf",
    ),
    # RPT-06 (#568): talaba kartasi va faollik lentasi
    path(
        "sections/<int:section_id>/students/<int:student_id>/card",
        views_card.StudentCardView.as_view(),
        name="section-student-card",
    ),
    path(
        "sections/<int:section_id>/students/<int:student_id>/feed",
        views_card.StudentFeedView.as_view(),
        name="section-student-feed",
    ),
]
