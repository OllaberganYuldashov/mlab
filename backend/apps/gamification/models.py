"""XP hisobi (GAM-01, #576; ADR-0013): append-only ledger — bitta hodisa uchun bitta qator.

`UNIQUE (student, kind, source_id)` — idempotentlik; UPDATE/DELETE DB trigger bilan rad etiladi.
`points` — qoida bo'yicha XP, `amount` — kunlik chegaradan keyin haqiqatda qo'shilgani.
`Badge` (GAM-03, #577) — talaba nishoni, `UNIQUE (student, code)`: bir marta beriladi.
`GamificationSettings` (GAM-07, #578) — talabaning reyting maxfiyligi (qator yo'q — standart).
"""

from __future__ import annotations

from typing import ClassVar

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Now
from django.utils.translation import gettext_lazy as _

from apps.gamification.rules import BadgeCode


class XpKind(models.TextChoices):
    LECTURE_COMPLETED = "lecture_completed", _("Ma'ruza yakunlandi")
    QUIZ_SUBMITTED = "quiz_submitted", _("Test topshirildi")
    QUIZ_SCORE = "quiz_score", _("Test natijasi oshdi")
    LAB_SUBMITTED = "lab_submitted", _("Laboratoriya topshirildi")
    LAB_SCORE = "lab_score", _("Laboratoriya bali oshdi")
    INDEPENDENT_SUBMITTED = "independent_submitted", _("Mustaqil topshiriq topshirildi")


class XpEvent(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="xp_events",
        db_index=False,  # (student, kind, source_id) unikal indeksi prefiks sifatida qoplaydi
    )
    kind = models.CharField(_("hodisa"), max_length=32, choices=XpKind.choices)
    # Manba obyekt ID'si (mavzu, topshiriq yoki urinish — `kind` ga qarab, ADR-0013 jadvali).
    source_id = models.BigIntegerField(_("manba"))
    points = models.PositiveSmallIntegerField(_("qoida bo'yicha XP"))
    amount = models.PositiveSmallIntegerField(_("qo'shilgan XP"))
    day = models.DateField(_("kun (Asia/Tashkent)"))
    created_at = models.DateTimeField(_("yaratilgan"), db_default=Now())

    class Meta:
        verbose_name = _("XP hodisasi")
        verbose_name_plural = _("XP hodisalari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["student", "kind", "source_id"], name="gamification_xp_once"
            ),
            models.CheckConstraint(
                condition=Q(kind__in=XpKind.values), name="gamification_xp_kind"
            ),
            models.CheckConstraint(
                condition=Q(source_id__gt=0), name="gamification_xp_source_positive"
            ),
            models.CheckConstraint(
                condition=Q(amount__lte=F("points")), name="gamification_xp_amount_le_points"
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["student", "day"], name="gamification_xp_student_day"),
        ]

    def __str__(self) -> str:
        return f"{self.student_id}: {self.kind}/{self.source_id} +{self.amount}"


class Badge(models.Model):
    """Olingan nishon (GAM-03). Shartlar — `rules.py`; beriladi faqat `service` da, qulf ostida."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="badges",
        db_index=False,  # (student, code) unikal indeksi prefiks sifatida qoplaydi
    )
    code = models.CharField(_("nishon"), max_length=32, choices=BadgeCode.choices)
    # Shartni bajargan hodisa vaqti (backfill'da — asl vaqt), yozilgan vaqt emas.
    awarded_at = models.DateTimeField(_("berilgan"))

    class Meta:
        verbose_name = _("nishon")
        verbose_name_plural = _("nishonlar")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["student", "code"], name="gamification_badge_once"),
            models.CheckConstraint(
                condition=Q(code__in=BadgeCode.values), name="gamification_badge_code"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.student_id}: {self.code}"


class GamificationSettings(models.Model):
    """Talabaning gamifikatsiya sozlamalari (GAM-07). Qator bo'lmasa — standart (ko'rinadi)."""

    student = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="gamification_settings",
    )
    hide_from_leaderboard = models.BooleanField(
        _("reytingdan yashirinish"), default=False, db_default=False
    )
    updated_at = models.DateTimeField(_("yangilangan"), auto_now=True)

    class Meta:
        verbose_name = _("gamifikatsiya sozlamasi")
        verbose_name_plural = _("gamifikatsiya sozlamalari")

    def __str__(self) -> str:
        return f"{self.student_id}: hidden={self.hide_from_leaderboard}"
