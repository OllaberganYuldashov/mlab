"""GRD-05, GRD-07 (#307): sertifikatlar Django Admin'da — ko'rish va bekor qilish (sabab bilan).

Ko'rish va bekor qilish — admin va super admin (egasining 2026-12-08 qarori): formada yagona
maydon — sabab; saqlash `service.revoke` orqali (audit bilan, qator bloklanadi). Bekor qilingan
sertifikat faqat ko'riladi (qaytarib bo'lmaydi). Qo'lda yaratish va o'chirish yo'q
(yaratish — signal). #560: "Joriy baho" filtri — faol sertifikat, lekin tasdiqlangan baho < 90
(o'qituvchi jurnalda `below_threshold` ogohlantirishini ko'rib, admin'ga murojaat qiladi).
"""

from __future__ import annotations

from typing import Any

from django import forms
from django.contrib import admin, messages
from django.db.models import Exists, OuterRef, QuerySet
from django.http import HttpRequest
from django.utils.translation import gettext_lazy as _

from apps.accounts.admin_access import RoleAccessAdmin
from apps.accounts.models import Role, User
from apps.certificates import service
from apps.certificates.models import MIN_SCORE, Certificate
from apps.grading.models import FinalGrade

_SHOWN = (
    "number",
    "full_name",
    "course_title",
    "instructor_name",
    "score",
    "issued_at",
    "revoked_at",
)


class RevokeForm(forms.ModelForm):  # type: ignore[type-arg]  # runtime generic emas
    revoke_reason = forms.CharField(
        label=_("Bekor qilish sababi"),
        max_length=service.REVOKE_REASON_MAX,
        strip=True,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text=_(
            "Sabab yozib saqlansa, sertifikat bekor qilinadi: tekshirish sahifasida "
            "\"bekor qilingan\" ko'rinadi, PDF yuklanmaydi. Qaytarib bo'lmaydi."
        ),
    )

    class Meta:
        model = Certificate
        fields = ("revoke_reason",)


class CurrentScoreFilter(admin.SimpleListFilter):
    title = _("joriy baho")
    parameter_name = "current_score"

    def lookups(self, request: HttpRequest, model_admin: Any) -> list[tuple[str, Any]]:
        return [("below", _("ball < 90 (faol sertifikat)"))]

    def queryset(
        self, request: HttpRequest, queryset: QuerySet[Certificate]
    ) -> QuerySet[Certificate]:
        if self.value() != "below":
            return queryset
        return queryset.filter(revoked_at__isnull=True, pk__in=_below_threshold_ids())


def _below_threshold_ids() -> QuerySet[Certificate, int]:
    low = FinalGrade.objects.filter(
        student_id=OuterRef("student_id"),
        course_id=OuterRef("course_id"),
        confirmed_score__lt=MIN_SCORE,
    )
    return Certificate.objects.filter(Exists(low)).values_list("pk", flat=True)


@admin.register(Certificate)
class CertificateAdmin(RoleAccessAdmin):
    view_roles = (Role.ADMIN, Role.SUPER_ADMIN)
    change_roles = (Role.ADMIN, Role.SUPER_ADMIN)  # faqat bekor qilish (forma — bitta maydon)
    list_display = ("number", "full_name", "course_title", "score", "issued_at", "revoked_at")
    list_filter = (("revoked_at", admin.EmptyFieldListFilter), CurrentScoreFilter)
    search_fields = ("number",)
    ordering = ("-issued_at",)
    form = RevokeForm
    fields = (*_SHOWN, "revoke_reason")
    readonly_fields = _SHOWN
    # QR kaliti (`token`) hech qayerda ko'rsatilmaydi — admin sahifasida ham.

    def has_change_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        if obj is not None and obj.revoked_at is not None:
            return False  # bekor qilingan — faqat ko'rish
        return super().has_change_permission(request, obj)

    def get_readonly_fields(self, request: HttpRequest, obj: Any = None) -> tuple[str, ...]:
        if not self.has_change_permission(request, obj):
            return (*_SHOWN, "revoke_reason")
        return _SHOWN

    def save_model(self, request: HttpRequest, obj: Certificate, form: Any, change: bool) -> None:
        actor = request.user
        assert isinstance(actor, User)  # has_change_permission kafolatlaydi  # noqa: S101
        try:
            service.revoke(obj.pk, actor=actor, reason=form.cleaned_data["revoke_reason"])
        except service.AlreadyRevokedError:
            messages.warning(request, _("Sertifikat allaqachon bekor qilingan."))
        obj.refresh_from_db()
