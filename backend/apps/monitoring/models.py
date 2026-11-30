"""Jonli monitoring (MON-01, MON-02): talaba x guruh x mavzu uchun joriy holat — bitta yozuv.

Tarix emas, faqat oxirgi holat: har hodisa yozuvni yangilaydi. Urinishlar soni `Submission` dan,
kod `LabWork` dan olinadi (takrorlanmaydi).
"""

from __future__ import annotations

from typing import ClassVar

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

STEP_MAX_LENGTH = 32  # AssignmentStep.key bilan bir xil
ERROR_MAX_LENGTH = 300


class LiveStatus(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="live_statuses",
        db_index=False,
    )
    section = models.ForeignKey(
        "sections.Section", on_delete=models.PROTECT, related_name="live_statuses", db_index=False
    )
    topic = models.ForeignKey(
        "courses.Topic", on_delete=models.PROTECT, related_name="live_statuses", db_index=False
    )
    step = models.CharField(_("qadam"), max_length=STEP_MAX_LENGTH, blank=True)
    step_since = models.DateTimeField(_("qadamda boshlagan"), null=True, blank=True)
    errors_on_step = models.PositiveSmallIntegerField(_("qadamdagi xatolar"), default=0)
    last_error = models.CharField(_("oxirgi xato"), max_length=ERROR_MAX_LENGTH, blank=True)
    ai_requests = models.PositiveIntegerField(_("AI murojaatlari"), default=0)
    last_seen = models.DateTimeField(_("oxirgi faollik"), null=True, blank=True)
    help_requested_at = models.DateTimeField(_("yordam so'ragan"), null=True, blank=True)
    # MON-04: o'qituvchi navbatdan "ko'rildi" qilgan vaqt; yangi so'rov uni tozalaydi.
    help_seen_at = models.DateTimeField(_("yordam ko'rildi"), null=True, blank=True)

    class Meta:
        verbose_name = _("jonli holat")
        verbose_name_plural = _("jonli holatlar")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            # Prefiks (section, topic) o'qituvchi panelining so'rovini ham qoplaydi.
            models.UniqueConstraint(
                fields=["section", "topic", "student"], name="monitoring_live_uniq"
            ),
            # Qadam va uning taymeri birga: qadamsiz taymer yoki taymersiz qadam bo'lmaydi.
            models.CheckConstraint(
                condition=Q(step="", step_since__isnull=True)
                | (~Q(step="") & Q(step_since__isnull=False)),
                name="monitoring_live_step_since",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            # FK'lar uchun (PROTECT tekshiruvi va talabaning o'z holati).
            models.Index(fields=["student"], name="monitoring_live_student"),
            models.Index(fields=["topic"], name="monitoring_live_topic"),
        ]

    def __str__(self) -> str:
        return f"{self.section_id}/{self.topic_id}/{self.student_id} {self.step}"


MESSAGE_MAX_LENGTH = 500


class InstructorMessage(models.Model):
    """MON-05: o'qituvchidan talabaga shaxsiy xabar yoki maslahat (guruh x mavzu ichida).

    Matn oddiy matn sifatida saqlanadi va ko'rsatiladi (HTML talqin qilinmaydi). Shaxsiy ma'lumot
    tashqi xizmatlarga yuborilmaydi.
    """

    section = models.ForeignKey(
        "sections.Section", on_delete=models.PROTECT, related_name="+", db_index=False
    )
    topic = models.ForeignKey(
        "courses.Topic", on_delete=models.PROTECT, related_name="+", db_index=False
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", db_index=False
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", db_index=False
    )
    text = models.CharField(_("matn"), max_length=MESSAGE_MAX_LENGTH)
    created_at = models.DateTimeField(_("yuborilgan"), auto_now_add=True)

    class Meta:
        verbose_name = _("o'qituvchi xabari")
        verbose_name_plural = _("o'qituvchi xabarlari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(condition=~Q(text=""), name="monitoring_message_text"),
        ]
        indexes: ClassVar[list[models.Index]] = [
            # Talabaning o'z xabarlari (eng yangisi birinchi); prefiks student FK'ni ham qoplaydi.
            models.Index(
                fields=["student", "section", "topic", "-created_at"],
                name="monitoring_msg_student",
            ),
            models.Index(fields=["section"], name="monitoring_msg_section"),
            models.Index(fields=["topic"], name="monitoring_msg_topic"),
            models.Index(fields=["sender"], name="monitoring_msg_sender"),
        ]

    def __str__(self) -> str:
        return f"{self.sender_id}->{self.student_id} {self.created_at:%Y-%m-%d %H:%M}"
