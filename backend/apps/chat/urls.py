from django.urls import URLPattern, path

from apps.chat import views

urlpatterns: list[URLPattern] = [
    path("me/chat", views.MyChatView.as_view(), name="my-chat"),
    path("sections/<int:section_id>/chat", views.SectionChatView.as_view(), name="section-chat"),
]
