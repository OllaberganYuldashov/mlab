"""Ustoz-AI murojaatlari va kunlik limit hisoblagichlari (AI-05, AI-06; I4-14, #230).

`TutorRequest` — har murojaat (AI-06): savol talaba yozganidek (o'qituvchi ko'radi; provayderga
esa faqat tozalangan nusxa ketadi — `privacy.redact`), javob, rejim, natija va vaqt. Kod
saqlanmaydi: u `LabWork` da bor, log hajmi kichik qoladi.

`TutorQuota` — Asia/Tashkent kuni bo'yicha hisoblagich: `student` bor — talabaning kunlik soni,
`student` NULL — platformaning umumiy soni. Har kun x talaba uchun bitta qator (qisman unikal
cheklovlar); hisob shartli `UPDATE ... WHERE used < limit` bilan — `quota.py`.
"""

from __future__ import annotations

from typing import ClassVar

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.courses.models import AiMode


class TutorOutcome(models.TextChoices):
    OK = "ok", _("Javob berildi")
    UNAVAILABLE = "unavailable", _("AI javob bermadi")


class TutorRequest(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", db_index=False
    )
    section = models.ForeignKey(
        "sections.Section", on_delete=models.PROTECT, related_name="+", db_index=False
    )
    topic = models.ForeignKey(
        "courses.Topic", on_delete=models.PROTECT, related_name="+", db_index=False
    )
    mode = models.CharField(_("rejim"), max_length=16, choices=AiMode.choices)
    question = models.TextField(_("savol"))
    answer = models.TextField(_("javob"), blank=True)
    outcome = models.CharField(_("natija"), max_length=16, choices=TutorOutcome.choices)
    prompt_version = models.CharField(_("ko'rsatma versiyasi"), max_length=16)
    # AI-11 (#724): modelning asl javobi namunaviy yechimning qancha qismini ochgan (0..1).
    # NULL — solishtirilmagan (lab yoki yechim yo'q, javob olinmagan, eski yozuv).
    leak_score = models.DecimalField(
        _("yechimga o'xshashlik"), max_digits=4, decimal_places=3, null=True, blank=True
    )
    # Talaba modelning birinchi javobini ko'rmagan: qayta so'ralgan yoki xavfsiz javob berilgan.
    leak_blocked = models.BooleanField(_("javob to'silgan"), default=False, db_default=False)
    # AI-10 (#728): qaysi qadamda va qaysi yordam darajasida javob berilgan ("" va NULL — eski yozuv
    # yoki mavzuda laboratoriya qadami yo'q).
    step_key = models.CharField(_("qadam"), max_length=32, blank=True, default="", db_default="")
    help_level = models.PositiveSmallIntegerField(_("yordam darajasi"), null=True, blank=True)
    created_at = models.DateTimeField(_("vaqt"), default=timezone.now)

    class Meta:
        verbose_name = _("AI murojaati")
        verbose_name_plural = _("AI murojaatlari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(condition=Q(mode__in=AiMode.values), name="tutor_request_mode"),
            models.CheckConstraint(
                condition=Q(outcome__in=TutorOutcome.values), name="tutor_request_outcome"
            ),
            # Javobsiz "ok" yoki javobli "unavailable" bo'lmaydi.
            models.CheckConstraint(
                condition=Q(outcome=TutorOutcome.OK, answer__gt="")
                | Q(outcome=TutorOutcome.UNAVAILABLE, answer=""),
                name="tutor_request_answer_outcome",
            ),
            models.CheckConstraint(
                condition=Q(leak_score__isnull=True) | Q(leak_score__gte=0, leak_score__lte=1),
                name="tutor_request_leak_score",
            ),
            models.CheckConstraint(
                condition=Q(help_level__isnull=True) | Q(help_level__gte=1, help_level__lte=4),
                name="tutor_request_help_level",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            # O'qituvchi logi: guruh x talaba, eng yangisi birinchi.
            models.Index(fields=["section", "student", "-created_at", "-id"], name="tutor_req_log"),
            # FK'lar uchun (PROTECT tekshiruvi).
            models.Index(fields=["student"], name="tutor_req_student"),
            models.Index(fields=["topic"], name="tutor_req_topic"),
        ]

    def __str__(self) -> str:
        at = f"{self.created_at:%Y-%m-%d %H:%M}"
        return f"{self.section_id}/{self.student_id} {at} {self.outcome}"


class TutorBudget(models.Model):
    """AI-12 (#725): "yuraklar" — o'ylab savol berishga undovchi zaxira, talabaga bitta qator.

    `tokens` — `updated_at` paytidagi qiymat; keyingi to'lish so'rov paytida hisoblanadi
    (`hearts.py`), fon vazifasi yo'q. Tarixiy qiymati yo'q — talaba bilan birga o'chadi.
    """

    student = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, primary_key=True, related_name="+"
    )
    tokens = models.DecimalField(_("yuraklar"), max_digits=5, decimal_places=2)
    updated_at = models.DateTimeField(_("yangilangan"))

    class Meta:
        verbose_name = _("AI yuraklari")
        verbose_name_plural = _("AI yuraklari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(condition=Q(tokens__gte=0), name="tutor_budget_tokens"),
        ]

    def __str__(self) -> str:
        return f"{self.student_id}: {self.tokens}"


class TutorQuota(models.Model):
    day = models.DateField(_("kun (Asia/Tashkent)"))
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
        null=True,
        blank=True,
        db_index=False,
    )
    used = models.PositiveIntegerField(_("ishlatilgan"), default=0)

    class Meta:
        verbose_name = _("AI kunlik hisoblagichi")
        verbose_name_plural = _("AI kunlik hisoblagichlari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["day", "student"],
                condition=Q(student__isnull=False),
                name="tutor_quota_student_day_uniq",
            ),
            models.UniqueConstraint(
                fields=["day"], condition=Q(student__isnull=True), name="tutor_quota_total_day_uniq"
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["student"], name="tutor_quota_student"),
        ]

    def __str__(self) -> str:
        return f"{self.day} {self.student_id or 'total'}: {self.used}"
