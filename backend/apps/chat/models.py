"""Guruh chati (COM-01) va e'lonlar (COM-03): guruh a'zolari va o'qituvchining xabarlari.

Chat xabari o'chirilmaydi, `deleted_at` bilan yashiriladi (COM-02 moderatsiyasi): tarix
izchil qoladi. E'lon — o'qituvchining o'z kontenti: tahrirlanadi va butunlay o'chiriladi.
Matn oddiy matn sifatida saqlanadi va ko'rsatiladi (HTML talqin qilinmaydi).
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, ClassVar

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

TEXT_MAX_LENGTH = 1000
ANNOUNCEMENT_MAX_LENGTH = 2000
MAX_CHAT_IMAGE_BYTES = 2 * 1024 * 1024  # COM-04: 2 MB gacha


class MessageScope(models.TextChoices):
    SECTION = "section", _("guruh")
    DIRECT = "direct", _("shaxsiy")
    LAB = "lab", _("laboratoriya")


class ChatImageType(models.TextChoices):
    PNG = "image/png", "PNG"
    JPEG = "image/jpeg", "JPEG"
    WEBP = "image/webp", "WebP"


# 1 muallif + 50 qabul qiluvchi (`THREAD_KEY_REGEX`), har ID ≤ 10 raqam, vergul bilan.
PARTICIPANTS_MAX_LENGTH = 51 * 11


def participants_key(user_ids: Iterable[int]) -> str:
    """Shaxsiy xabar ishtirokchilari, takrorsiz va o'sish tartibida: `"3,7,12"` (#673)."""
    return ",".join(str(i) for i in sorted(set(user_ids)))


class ChatMessage(models.Model):
    section = models.ForeignKey(
        "sections.Section", on_delete=models.PROTECT, related_name="+", db_index=False
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", db_index=False
    )
    scope = models.CharField(
        _("qamrov"),
        max_length=12,
        choices=MessageScope.choices,
        default=MessageScope.SECTION,
        db_default=MessageScope.SECTION,
    )
    topic = models.ForeignKey(
        "courses.Topic",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        db_index=False,
    )
    text = models.CharField(
        _("matn"), max_length=TEXT_MAX_LENGTH, blank=True, default="", db_default=""
    )
    has_image = models.BooleanField(_("rasm bor"), default=False, db_default=False)
    # #673: shaxsiy xabar ishtirokchilari (muallif + qabul qiluvchilar) — `participants_key()`;
    # boshqa qamrovlarda bo'sh. Suhbatlar ro'yxati shu ustun bo'yicha SQL'da guruhlanadi.
    participants = models.CharField(
        _("ishtirokchilar"),
        max_length=PARTICIPANTS_MAX_LENGTH,
        blank=True,
        default="",
        db_default="",
        editable=False,
    )
    created_at = models.DateTimeField(_("yuborilgan"), auto_now_add=True)
    deleted_at = models.DateTimeField(_("o'chirilgan"), null=True, blank=True)

    class Meta:
        verbose_name = _("chat xabari")
        verbose_name_plural = _("chat xabarlari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=~Q(text="") | Q(has_image=True), name="chat_message_text"
            ),
            models.CheckConstraint(
                condition=Q(scope__in=MessageScope.values), name="chat_message_scope"
            ),
            models.CheckConstraint(
                condition=(Q(scope=MessageScope.LAB) & Q(topic__isnull=False))
                | (~Q(scope=MessageScope.LAB) & Q(topic__isnull=True)),
                name="chat_message_lab_topic",
            ),
            models.CheckConstraint(
                condition=(Q(scope=MessageScope.DIRECT) & ~Q(participants=""))
                | (~Q(scope=MessageScope.DIRECT) & Q(participants="")),
                name="chat_message_direct_participants",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            # Tarix: guruh bo'yicha keyset (id < before ORDER BY id DESC);
            # prefiks section FK'ni ham qoplaydi.
            models.Index(fields=["section", "-id"], name="chat_message_section_id"),
            models.Index(
                fields=["section", "scope", "topic", "-id"],
                name="chat_message_section_scope_id",
            ),
            models.Index(fields=["author"], name="chat_message_author"),
            models.Index(fields=["topic"], name="chat_message_topic"),
            # #673: shaxsiy suhbatlar GROUP BY va bitta suhbatdagi o'qilmaganlar (COUNT).
            models.Index(
                fields=["section", "participants", "id"],
                name="chat_message_direct_thread",
                condition=Q(scope=MessageScope.DIRECT),
            ),
        ]

    def __str__(self) -> str:
        return f"{self.section_id}/{self.pk} {self.author_id}"


class ChatMessageRecipient(models.Model):
    """Shaxsiy xabar qabul qiluvchilari (`scope = direct`)."""

    message = models.ForeignKey(
        ChatMessage, on_delete=models.CASCADE, related_name="recipient_links", db_index=False
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", db_index=False
    )

    class Meta:
        verbose_name = _("chat qabul qiluvchisi")
        verbose_name_plural = _("chat qabul qiluvchilari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["message", "user"], name="chat_recipient_uniq"),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["user", "message"], name="chat_recipient_user_msg"),
        ]

    def __str__(self) -> str:
        return f"{self.message_id}->{self.user_id}"


class ChatImage(models.Model):
    """Chat xabariga biriktirilgan qayta kodlangan rasm (bazada, EXIF/metadatasiz)."""

    message = models.OneToOneField(ChatMessage, on_delete=models.CASCADE, related_name="image")
    content_type = models.CharField(_("MIME turi"), max_length=32, choices=ChatImageType.choices)
    sha256 = models.CharField(_("SHA-256"), max_length=64)
    size = models.PositiveIntegerField(_("hajmi (bayt)"))
    width = models.PositiveIntegerField(_("kengligi"))
    height = models.PositiveIntegerField(_("balandligi"))
    data = models.BinaryField(_("rasm baytlari"))

    class Meta:
        verbose_name = _("chat rasmi")
        verbose_name_plural = _("chat rasmlari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(content_type__in=ChatImageType.values),
                name="chat_image_content_type",
            ),
            models.CheckConstraint(
                condition=Q(sha256__regex=r"^[0-9a-f]{64}$"), name="chat_image_sha256"
            ),
            models.CheckConstraint(
                condition=Q(size__gte=1, size__lte=MAX_CHAT_IMAGE_BYTES), name="chat_image_size"
            ),
            models.CheckConstraint(
                condition=Q(width__gte=1, height__gte=1), name="chat_image_dims"
            ),
        ]

    def __str__(self) -> str:
        return f"image#{self.message_id} ({self.content_type})"


class LabCommentChannel(models.Model):
    """Har guruh x laboratoriya uchun izohlar kanali holati (o'qituvchi ochadi/yopadi)."""

    section = models.ForeignKey(
        "sections.Section", on_delete=models.PROTECT, related_name="+", db_index=False
    )
    topic = models.ForeignKey(
        "courses.Topic", on_delete=models.PROTECT, related_name="+", db_index=False
    )
    is_open = models.BooleanField(_("ochiq"), default=True, db_default=True)
    updated_at = models.DateTimeField(_("yangilangan"), auto_now=True)

    class Meta:
        verbose_name = _("laboratoriya izoh kanali")
        verbose_name_plural = _("laboratoriya izoh kanallari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["section", "topic"], name="chat_lab_channel_uniq"),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["topic"], name="chat_lab_channel_topic"),
        ]

    def __str__(self) -> str:
        return f"{self.section_id}/{self.topic_id}: {self.is_open}"


class Announcement(models.Model):
    section = models.ForeignKey(
        "sections.Section", on_delete=models.PROTECT, related_name="+", db_index=False
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+", db_index=False
    )
    text = models.CharField(_("matn"), max_length=ANNOUNCEMENT_MAX_LENGTH)
    # #565: ikkalasi bir vaqtdan — yangi e'lon "(tahrirlangan)" ko'rinmasin (auto_now_add va
    # auto_now vaqtni alohida olib, mikrosekundda farq qilardi). Tahrirda `updated_at` view'da.
    created_at = models.DateTimeField(_("yaratilgan"), default=timezone.now)
    updated_at = models.DateTimeField(_("o'zgartirilgan"), default=timezone.now)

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

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self._state.adding:
            self.updated_at = self.created_at
        super().save(*args, **kwargs)


# COM-08 (#573): suhbat kaliti — foydalanuvchiga nisbatan. `direct:` dan keyin boshqa ishtirokchilar
# ID'lari o'sish tartibida (frontend `directThreadId` bilan bir xil); `lab:` dan keyin mavzu kodi.
THREAD_KEY_MAX_LENGTH = 600  # 50 ishtirokchi x 11 belgi
THREAD_KEY_REGEX = r"^(section|lab:[^/ ,]{1,8}|direct:[1-9][0-9]{0,9}(,[1-9][0-9]{0,9}){0,49})$"


class ChatThreadState(models.Model):
    """Foydalanuvchining suhbat holati (COM-08): oxirgi o'qilgan xabar, mute va pin.

    Faqat egasiga tegishli — boshqa foydalanuvchilar va moderatsiyaga (COM-02) ta'sir qilmaydi.
    Qator birinchi o'zgarishda yaratiladi; yo'q bo'lsa — hammasi default (`0`, `False`).
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+", db_index=False
    )
    section = models.ForeignKey(
        "sections.Section", on_delete=models.CASCADE, related_name="+", db_index=False
    )
    thread_key = models.CharField(_("suhbat kaliti"), max_length=THREAD_KEY_MAX_LENGTH)
    last_read_id = models.BigIntegerField(_("oxirgi o'qilgan xabar"), default=0, db_default=0)
    muted = models.BooleanField(_("ovozsiz"), default=False, db_default=False)
    pinned = models.BooleanField(_("qadalgan"), default=False, db_default=False)
    updated_at = models.DateTimeField(_("yangilangan"), auto_now=True)

    class Meta:
        verbose_name = _("suhbat holati")
        verbose_name_plural = _("suhbat holatlari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            # Prefiks (user) FK indeksini ham qoplaydi; ro'yxat — (user, section) bo'yicha.
            models.UniqueConstraint(
                fields=["user", "section", "thread_key"], name="chat_thread_state_uniq"
            ),
            models.CheckConstraint(
                condition=Q(thread_key__regex=THREAD_KEY_REGEX), name="chat_thread_state_key"
            ),
            models.CheckConstraint(
                condition=Q(last_read_id__gte=0), name="chat_thread_state_last_read"
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["section"], name="chat_thread_state_section"),
        ]

    def __str__(self) -> str:
        return f"{self.user_id}/{self.section_id}/{self.thread_key}"


class ChatMessageHidden(models.Model):
    """Faqat menda o'chirish (COM-08): xabar shu foydalanuvchining tarixidan yashiriladi."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+", db_index=False
    )
    message = models.ForeignKey(
        ChatMessage, on_delete=models.CASCADE, related_name="+", db_index=False
    )
    created_at = models.DateTimeField(_("yashirilgan"), auto_now_add=True)

    class Meta:
        verbose_name = _("yashirilgan xabar")
        verbose_name_plural = _("yashirilgan xabarlar")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["user", "message"], name="chat_message_hidden_uniq"),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["message"], name="chat_message_hidden_message"),
        ]

    def __str__(self) -> str:
        return f"{self.user_id} x {self.message_id}"
