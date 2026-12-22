"""Audit jurnali (ADM-02): kim, nima, qachon, qaysi obyekt, oldingi va yangi qiymat.

Faqat qo'shiladi (append-only): model, QuerySet va DB trigger darajasida yangilash va
o'chirish taqiqlangan.
Yozish faqat `apps.audit.record(...)` orqali — u secret maydonlarni olib tashlaydi.
"""

from __future__ import annotations

from typing import Any, ClassVar, NoReturn

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models
from django.db.models import Q
from django.db.models.functions import Now
from django.utils.translation import gettext_lazy as _


class AppendOnlyError(Exception):
    """Audit yozuvini o'zgartirish yoki o'chirishga urinish."""


class Action(models.TextChoices):
    LOGIN = "login", _("Kirish")
    LOGIN_FAILED = "login_failed", _("Muvaffaqiyatsiz kirish")
    LOGOUT = "logout", _("Chiqish")
    ROLE_CHANGED = "role_changed", _("Rol o'zgardi")
    USER_ACTIVE_CHANGED = "user_active_changed", _("Akkaunt faolligi o'zgardi")
    PASSWORD_RESET = "password_reset", _("Parol tiklandi")
    PASSWORD_CHANGED = "password_changed", _("Parol almashtirildi")
    INSTRUCTOR_CREATED = "instructor_created", _("O'qituvchi akkaunti yaratildi")
    STUDENT_LIMIT_CHANGED = "student_limit_changed", _("Talaba limiti o'zgardi")
    GRADE_CHANGED = "grade_changed", _("Baho o'zgardi")
    ACCESS_WINDOW_CHANGED = "access_window_changed", _("Kirish oynasi o'zgardi")
    # I1: guruhlar va a'zolik (SEC, SET)
    SECTION_CREATED = "section_created", _("Guruh yaratildi")
    SECTION_UPDATED = "section_updated", _("Guruh o'zgartirildi")
    JOIN_TOKEN_ROTATED = "join_token_rotated", _("Qo'shilish havolasi yangilandi")
    JOIN_TOKEN_DISABLED = "join_token_disabled", _("Qo'shilish havolasi o'chirildi")
    MEMBERSHIP_APPROVED = "membership_approved", _("A'zolik tasdiqlandi")
    MEMBERSHIP_REJECTED = "membership_rejected", _("A'zolik rad etildi")
    MEMBERSHIP_MOVED = "membership_moved", _("Talaba boshqa guruhga o'tkazildi")
    MEMBERSHIP_REMOVED = "membership_removed", _("Talaba guruhdan chiqarildi")
    SECTION_SETTINGS_CHANGED = "section_settings_changed", _("Guruh sozlamalari o'zgardi")
    DEADLINE_CHANGED = "deadline_changed", _("Topshirish muddati o'zgardi")
    # I2
    CONTENT_EDITED = "content_edited", _("Kontent admin'da tuzatildi")
    LEVEL_CHANGED = "level_changed", _("Topshiriq darajasi o'zgardi")
    # I4
    CHAT_MESSAGE_DELETED = "chat_message_deleted", _("Chat xabari o'chirildi")
    # I5 (#438)
    INTEGRITY_NOTE_SAVED = "integrity_note_saved", _("Halollik izohi saqlandi")
    INTEGRITY_NOTE_DELETED = "integrity_note_deleted", _("Halollik izohi o'chirildi")
    ANNOUNCEMENT_CREATED = "announcement_created", _("E'lon yaratildi")
    ANNOUNCEMENT_UPDATED = "announcement_updated", _("E'lon tahrirlandi")
    ANNOUNCEMENT_DELETED = "announcement_deleted", _("E'lon o'chirildi")
    DIRECTION_CREATED = "direction_created", _("Yo'nalish yaratildi")
    DIRECTION_UPDATED = "direction_updated", _("Yo'nalish tahrirlandi")
    DIRECTION_DELETED = "direction_deleted", _("Yo'nalish o'chirildi")
    # AUTH-09 (#365): faqat qaysi maydon o'zgargani (qiymatlar audit'ga tushmaydi)
    PROFILE_CONTACT_CHANGED = "profile_contact_changed", _("Profil email/telefoni o'zgardi")
    # GRD-07 (#307): sabab matni audit'ga tushmaydi — faqat uzunlik va xesh (`text_digest`)
    CERTIFICATE_REVOKED = "certificate_revoked", _("Sertifikat bekor qilindi")
    # GRD-05 (#747): aktyor — ballni tasdiqlagan; bekor qilingandan keyingi qayta berish ham
    CERTIFICATE_ISSUED = "certificate_issued", _("Sertifikat berildi")
    # #489: infratuzilma xatosidan keyin qayta baholash (`manage.py regrade_submissions`)
    SUBMISSION_REGRADED = "submission_regraded", _("Topshiriq qayta baholashga qo'yildi")
    # AUTH-10 (#574): nazorat oynasi paytidagi kirish boshqa sessiyalarni bekor qildi
    SESSION_REPLACED_PROCTORED = (
        "session_replaced_proctored",
        _("Nazorat oynasida boshqa sessiyalar yopildi"),
    )


class AuditLogQuerySet(models.QuerySet["AuditLog"]):
    def update(self, **kwargs: Any) -> NoReturn:
        raise AppendOnlyError("Audit jurnali o'zgartirilmaydi.")

    def delete(self) -> NoReturn:
        raise AppendOnlyError("Audit jurnali o'chirilmaydi.")


class AuditLog(models.Model):
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,  # tarixi bor foydalanuvchi izsiz o'chirilmaydi
        null=True,  # null — tizim harakati
        blank=True,
        related_name="+",
        db_index=False,  # (actor, created_at) indeksi yetarli
        verbose_name=_("kim"),
    )
    action = models.CharField(_("harakat"), max_length=32, choices=Action.choices)
    target_type = models.CharField(_("obyekt turi"), max_length=100)
    target_id = models.CharField(_("obyekt id"), max_length=64)
    before = models.JSONField(_("oldin"), default=dict, encoder=DjangoJSONEncoder)
    after = models.JSONField(_("keyin"), default=dict, encoder=DjangoJSONEncoder)
    request_id = models.CharField(_("so'rov id"), max_length=64, default="", blank=True)
    created_at = models.DateTimeField(_("vaqt"), db_default=Now(), editable=False)

    objects: ClassVar[models.Manager[AuditLog]] = AuditLogQuerySet.as_manager()

    class Meta:
        verbose_name = _("audit yozuvi")
        verbose_name_plural = _("audit jurnali")
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["target_type", "target_id", "created_at"], name="audit_target_created_idx"
            ),
            models.Index(fields=["actor", "created_at"], name="audit_actor_created_idx"),
            # Admin jurnali `-created_at` bo'yicha tartiblanadi (#416).
            models.Index(fields=["created_at"], name="audit_created_idx"),
            # #555 (ARX-12): admin `list_filter=action` + `-created_at` tartibi.
            models.Index(fields=["action", "created_at"], name="audit_action_created_idx"),
        ]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(action__in=Action.values), name="audit_auditlog_action_valid"
            ),
        ]

    def __str__(self) -> str:
        return f"AuditLog#{self.pk} {self.action} {self.target_type}#{self.target_id}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        if not self._state.adding:
            raise AppendOnlyError("Audit jurnali o'zgartirilmaydi.")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> NoReturn:
        raise AppendOnlyError("Audit jurnali o'chirilmaydi.")
