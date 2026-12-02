from django.urls import URLPattern, path

from apps.chat import views

urlpatterns: list[URLPattern] = [
    path("me/chat", views.MyChatView.as_view(), name="my-chat"),
    path("sections/<int:section_id>/chat", views.SectionChatView.as_view(), name="section-chat"),
    path(
        "sections/<int:section_id>/chat/<int:message_id>",
        views.SectionChatMessageView.as_view(),
        name="section-chat-message",
    ),
    path("me/announcements", views.MyAnnouncementsView.as_view(), name="my-announcements"),
    path(
        "sections/<int:section_id>/announcements",
        views.SectionAnnouncementsView.as_view(),
        name="section-announcements",
    ),
    path(
        "sections/<int:section_id>/announcements/<int:announcement_id>",
        views.SectionAnnouncementView.as_view(),
        name="section-announcement",
    ),
]
