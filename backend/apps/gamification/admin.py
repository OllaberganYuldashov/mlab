"""Django Admin: XP hodisalari va nishonlar — faqat ko'rish (ADR-0013)."""

from __future__ import annotations

from django.contrib import admin

from apps.accounts.admin_access import RoleAccessAdmin
from apps.accounts.models import Role
from apps.gamification.models import Badge, XpEvent


@admin.register(XpEvent)
class XpEventAdmin(RoleAccessAdmin):
    view_roles = (Role.SUPER_ADMIN, Role.ADMIN)
    list_display = ("created_at", "student", "kind", "source_id", "points", "amount", "day")
    list_filter = ("kind",)
    ordering = ("-created_at",)
    list_select_related = ("student",)
    # add/change/delete rollari bo'sh: hech kimga ruxsat yo'q (append-only).


@admin.register(Badge)
class BadgeAdmin(RoleAccessAdmin):
    view_roles = (Role.SUPER_ADMIN, Role.ADMIN)
    list_display = ("awarded_at", "student", "code")
    list_filter = ("code",)
    ordering = ("-awarded_at",)
    list_select_related = ("student",)
    # Nishon faqat `service` da beriladi (shart tekshiriladi) — qo'lda berish/o'chirish yo'q.
