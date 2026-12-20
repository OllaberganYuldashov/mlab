from django.urls import URLPattern, path

from apps.chat import views, views_announcements, views_lab_comments, views_threads

urlpatterns: list[URLPattern] = [
    path("me/chat", views.MyChatView.as_view(), name="my-chat"),
    path("me/chat/threads", views_threads.MyThreadsView.as_view(), name="my-chat-threads"),
    path("me/chat/threads/<str:key>", views_threads.MyThreadView.as_view(), name="my-chat-thread"),
    path(
        "me/chat/messages/<int:message_id>/hide",
        views_threads.MyMessageHideView.as_view(),
        name="my-chat-message-hide",
    ),
    path(
        "sections/<int:section_id>/chat/threads",
        views_threads.SectionThreadsView.as_view(),
        name="section-chat-threads",
    ),
    path(
        "sections/<int:section_id>/chat/threads/<str:key>",
        views_threads.SectionThreadView.as_view(),
        name="section-chat-thread",
    ),
    path(
        "sections/<int:section_id>/chat/messages/<int:message_id>/hide",
        views_threads.SectionMessageHideView.as_view(),
        name="section-chat-message-hide",
    ),
    path("me/chat/recipients", views.MyChatRecipientsView.as_view(), name="my-chat-recipients"),
    path("chat/images/<int:message_id>", views.ChatImageView.as_view(), name="chat-image"),
    path("sections/<int:section_id>/chat", views.SectionChatView.as_view(), name="section-chat"),
    path(
        "sections/<int:section_id>/chat/<int:message_id>",
        views.SectionChatMessageView.as_view(),
        name="section-chat-message",
    ),
    path(
        "labs/<str:code>/comments",
        views_lab_comments.MyLabCommentsView.as_view(),
        name="my-lab-comments",
    ),
    path(
        "sections/<int:section_id>/labs/<str:code>/comments",
        views_lab_comments.SectionLabCommentsView.as_view(),
        name="section-lab-comments",
    ),
    path(
        "sections/<int:section_id>/labs/<str:code>/comments/state",
        views_lab_comments.SectionLabCommentsStateView.as_view(),
        name="section-lab-comments-state",
    ),
    path(
        "sections/<int:section_id>/labs/<str:code>/comments/<int:message_id>",
        views_lab_comments.SectionLabCommentMessageView.as_view(),
        name="section-lab-comment-message",
    ),
    path(
        "me/announcements",
        views_announcements.MyAnnouncementsView.as_view(),
        name="my-announcements",
    ),
    path(
        "sections/<int:section_id>/announcements",
        views_announcements.SectionAnnouncementsView.as_view(),
        name="section-announcements",
    ),
    path(
        "sections/<int:section_id>/announcements/<int:announcement_id>",
        views_announcements.SectionAnnouncementView.as_view(),
        name="section-announcement",
    ),
]
