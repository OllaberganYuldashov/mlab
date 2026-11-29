from django.urls import URLPattern, path

from apps.monitoring import views

urlpatterns: list[URLPattern] = [
    path("labs/<str:code>/activity", views.LabActivityView.as_view(), name="lab-activity"),
    path(
        "sections/<int:section_id>/monitoring",
        views.SectionMonitorView.as_view(),
        name="section-monitoring",
    ),
]
