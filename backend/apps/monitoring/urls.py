from django.urls import URLPattern, path

from apps.monitoring import views, views_activity, views_messages, views_presence, views_system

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
    # RPT-03 (#312): faollik hodisalari
    path("me/activity", views_activity.MyActivityView.as_view(), name="my-activity"),
    path(
        "sections/<int:section_id>/students/<int:student_id>/activity",
        views_activity.StudentActivityView.as_view(),
        name="section-student-activity",
    ),
    # MON-09, MON-10 (#569): onlayn holat
    path("me/presence", views_presence.MyPresenceView.as_view(), name="my-presence"),
    path(
        "sections/<int:section_id>/presence",
        views_presence.SectionPresenceView.as_view(),
        name="section-presence",
    ),
    path("me/live-count", views_presence.LiveCountView.as_view(), name="my-live-count"),
    path("admin/system-status", views_system.SystemStatusView.as_view(), name="system-status"),
]
