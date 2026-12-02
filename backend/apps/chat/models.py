"""Guruh chati (COM-01) va e'lonlar (COM-03): guruh a'zolari va o'qituvchining xabarlari.

Chat xabari o'chirilmaydi, `deleted_at` bilan yashiriladi (COM-02 moderatsiyasi): tarix
izchil qoladi. E'lon — o'qituvchining o'z kontenti: tahrirlanadi va butunlay o'chiriladi.
Matn oddiy matn sifatida saqlanadi va ko'rsatiladi (HTML talqin qilinmaydi).
"""

from __future__ import annotations

from typing import ClassVar

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

TEXT_MAX_LENGTH = 1000
ANNOUNCEMENT_MAX_LENGTH = 2000


class ChatMessage(models.Model):
    section = models.ForeignKey(
        "sections.Section", on_delete=models.PROTECT, related_name="+", db_index=False
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", db_index=False
    )
    text = models.CharField(_("matn"), max_length=TEXT_MAX_LENGTH)
    created_at = models.DateTimeField(_("yuborilgan"), auto_now_add=True)
    deleted_at = models.DateTimeField(_("o'chirilgan"), null=True, blank=True)

    class Meta:
        verbose_name = _("chat xabari")
        verbose_name_plural = _("chat xabarlari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(condition=~Q(text=""), name="chat_message_text"),
        ]
        indexes: ClassVar[list[models.Index]] = [
            # Tarix: guruh bo'yicha keyset (id < before ORDER BY id DESC);
            # prefiks section FK'ni ham qoplaydi.
            models.Index(fields=["section", "-id"], name="chat_message_section_id"),
            models.Index(fields=["author"], name="chat_message_author"),
        ]

    def __str__(self) -> str:
        return f"{self.section_id}/{self.pk} {self.author_id}"


class Announcement(models.Model):
    section = models.ForeignKey(
        "sections.Section", on_delete=models.PROTECT, related_name="+", db_index=False
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", db_index=False
    )
    text = models.CharField(_("matn"), max_length=ANNOUNCEMENT_MAX_LENGTH)
    created_at = models.DateTimeField(_("yaratilgan"), auto_now_add=True)
    updated_at = models.DateTimeField(_("o'zgartirilgan"), auto_now=True)

    class Meta:
        verbose_name = _("e'lon")
        verbose_name_plural = _("e'lonlar")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(condition=~Q(text=""), name="announcement_text"),
        ]
        indexes: ClassVar[list[models.Index]] = [
            # Ro'yxat: guruh bo'yicha eng yangisi birinchi; prefiks section FK'ni ham qoplaydi.
            models.Index(fields=["section", "-id"], name="announcement_section_id"),
            models.Index(fields=["author"], name="announcement_author"),
        ]

    def __str__(self) -> str:
        return f"{self.section_id}/{self.pk}"
