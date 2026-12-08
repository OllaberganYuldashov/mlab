"""GRD-05: sertifikatlar admin'da faqat ko'rish uchun (admin, super admin); qo'lda o'zgarmaydi."""

from __future__ import annotations

from django.contrib import admin

from apps.accounts.admin_access import RoleAccessAdmin
from apps.accounts.models import Role
from apps.certificates.models import Certificate


@admin.register(Certificate)
class CertificateAdmin(RoleAccessAdmin):
    view_roles = (Role.ADMIN, Role.SUPER_ADMIN)
    list_display = ("number", "full_name", "course_title", "score", "issued_at", "revoked_at")
    search_fields = ("number",)
    ordering = ("-issued_at",)
    exclude = ("token",)  # QR kaliti admin sahifasida ham ko'rinmaydi
    # add/change/delete rollari bo'sh: yaratish — faqat signal, bekor qilish — #307.
