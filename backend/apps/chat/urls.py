from django.urls import URLPattern, path

from apps.chat import views

urlpatterns: list[URLPattern] = [
    path("me/chat", views.MyChatView.as_view(), name="my-chat"),
    path("me/chat/recipients", views.MyChatRecipientsView.as_view(), name="my-chat-recipients"),
    path("chat/images/<int:message_id>", views.ChatImageView.as_view(), name="chat-image"),
    path("sections/<int:section_id>/chat", views.SectionChatView.as_view(), name="section-chat"),
    path(
        "sections/<int:section_id>/chat/<int:message_id>",
        views.SectionChatMessageView.as_view(),
        name="section-chat-message",
    ),
    path("labs/<str:code>/comments", views.MyLabCommentsView.as_view(), name="my-lab-comments"),
    path(
        "sections/<int:section_id>/labs/<str:code>/comments",
        views.SectionLabCommentsView.as_view(),
        name="section-lab-comments",
    ),
    path(
        "sections/<int:section_id>/labs/<str:code>/comments/state",
        views.SectionLabCommentsStateView.as_view(),
        name="section-lab-comments-state",
    ),
    path(
        "sections/<int:section_id>/labs/<str:code>/comments/<int:message_id>",
        views.SectionLabCommentMessageView.as_view(),
        name="section-lab-comment-message",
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
