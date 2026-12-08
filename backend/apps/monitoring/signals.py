"""RPT-03 (#312): kirish/chiqish faollik jurnaliga (API va Django Admin login'i uchun bir xil)."""

from __future__ import annotations

from typing import Any

from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver
from django.http import HttpRequest

from apps.accounts.models import User
from apps.monitoring import activity


@receiver(user_logged_in, dispatch_uid="monitoring_activity_login")
def _on_login(sender: Any, request: HttpRequest | None, user: User, **kwargs: Any) -> None:
    if request is not None:
        activity.best_effort(activity.start_session, request, user)


@receiver(user_logged_out, dispatch_uid="monitoring_activity_logout")
def _on_logout(sender: Any, request: HttpRequest | None, user: User | None, **kwargs: Any) -> None:
    if request is not None and isinstance(user, User):
        activity.best_effort(activity.end_session, request, user)
