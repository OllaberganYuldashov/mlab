from django.urls import URLPattern, path

from apps.monitoring import views, views_messages, views_system

urlpatterns: list[URLPattern] = [
    path("labs/<str:code>/activity", views.LabActivityView.as_view(), name="lab-activity"),
    path("labs/<str:code>/messages", views_messages.LabMessagesView.as_view(), name="lab-messages"),
    path(
        "sections/<int:section_id>/monitoring/messages",
        views_messages.SectionMessageView.as_view(),
        name="section-monitoring-messages",
    ),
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
    path("admin/system-status", views_system.SystemStatusView.as_view(), name="system-status"),
]
