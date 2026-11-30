from django.urls import URLPattern, path

from apps.monitoring import views

urlpatterns: list[URLPattern] = [
    path("labs/<str:code>/activity", views.LabActivityView.as_view(), name="lab-activity"),
    path("labs/<str:code>/help", views.LabHelpView.as_view(), name="lab-help"),
    path(
        "sections/<int:section_id>/monitoring/help/<int:student_id>/seen",
        views.HelpSeenView.as_view(),
        name="section-monitoring-help-seen",
    ),
    path(
        "sections/<int:section_id>/monitoring",
        views.SectionMonitorView.as_view(),
        name="section-monitoring",
    ),
]
