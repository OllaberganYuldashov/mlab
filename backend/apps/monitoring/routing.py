from django.urls import path

from apps.monitoring.consumers import MonitorConsumer

websocket_urlpatterns = [
    path("ws/sections/<int:section_id>/monitoring", MonitorConsumer.as_asgi()),
]
