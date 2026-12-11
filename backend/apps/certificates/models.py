"""GRD-05 (#306): sertifikat — 90+ ball tasdiqlanganda bir marta yaratiladigan hujjat yozuvi.

FIO, kurs va o'qituvchi nomi berilgan paytdagi holatida saqlanadi (hujjat keyin o'zgarmaydi).
`number` — hujjatdagi noyob raqam; `token` — QR'dagi tekshirish havolasi uchun taxmin qilib
bo'lmaydigan kalit (GRD-06, #307). Bekor qilish (`revoked_at` + sabab) — #307.
Talaba + kurs uchun bir vaqtda faqat bitta **faol** (bekor qilinmagan) sertifikat (#560): bekor
qilingandan keyin ≥ 90 qayta tasdiqlansa yangi raqamli sertifikat beriladi, eskisi tarixda qoladi.
`score` — berilgan paytdagi ball (keyin baho o'zgarsa ham hujjat o'zgarmaydi).
"""

from __future__ import annotations

from typing import ClassVar

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.courses.models import Course

MIN_SCORE = 90


class Certificate(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="certificates",
        db_index=False,  # (student, course) indeksi qoplaydi
    )
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="certificates")
    section = models.ForeignKey(
        "sections.Section", on_delete=models.PROTECT, related_name="certificates"
    )
    number = models.CharField(_("raqam"), max_length=32, unique=True)
    token = models.CharField(_("tekshirish kaliti"), max_length=64, unique=True)
    score = models.DecimalField(_("ball"), max_digits=5, decimal_places=2)
    full_name = models.TextField(_("FIO"))
    course_title = models.TextField(_("kurs"))
    instructor_name = models.TextField(_("o'qituvchi"))
    issued_at = models.DateTimeField(_("berilgan vaqt"), default=timezone.now)
    revoked_at = models.DateTimeField(_("bekor qilingan vaqt"), null=True, blank=True)
    revoke_reason = models.CharField(_("bekor qilish sababi"), max_length=500, blank=True)

    class Meta:
        verbose_name = _("sertifikat")
        verbose_name_plural = _("sertifikatlar")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["student", "course"],
                condition=Q(revoked_at__isnull=True),
                name="certificates_certificate_active_uniq",
            ),
            models.CheckConstraint(
                condition=Q(score__gte=MIN_SCORE, score__lte=100),
                name="certificates_certificate_score_range",
            ),
            models.CheckConstraint(
                condition=(Q(revoked_at__isnull=True) & Q(revoke_reason=""))
                | (Q(revoked_at__isnull=False) & Q(revoke_reason__regex=r"\S")),
                name="certificates_certificate_revoke_reason",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            # Talabaning barcha sertifikatlari (bekor qilinganlari ham) — qisman indeks qoplamaydi.
            models.Index(fields=["student", "course"], name="cert_student_course_idx"),
        ]

    def __str__(self) -> str:
        return self.number
