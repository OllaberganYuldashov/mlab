from django.urls import path

from apps.chat.consumers import StaffChatConsumer

websocket_urlpatterns = [
    path("ws/sections/<int:section_id>/chat", StaffChatConsumer.as_asgi()),
]
