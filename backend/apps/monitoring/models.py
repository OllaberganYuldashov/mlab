"""Jonli monitoring (MON-01, MON-02): talaba x guruh x mavzu uchun joriy holat — bitta yozuv.

Tarix emas, faqat oxirgi holat: har hodisa yozuvni yangilaydi. Urinishlar soni `Submission` dan,
kod `LabWork` dan olinadi (takrorlanmaydi).
"""

from __future__ import annotations

from typing import ClassVar

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone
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


# --- MON-09, MON-10 (#569): onlayn holat va joriy faoliyat ---


class PresenceKind(models.TextChoices):
    LECTURE = "lecture", _("Ma'ruza")
    LAB = "lab", _("Laboratoriya")
    QUIZ = "quiz", _("Test")
    OTHER = "other", _("Boshqa sahifa")


PRESENCE_PATH_MAX_LENGTH = 200  # PATH_MAX_LENGTH bilan bir xil (pastda, faollik jurnali)


class StudentPresence(models.Model):
    """Talabaning oxirgi heartbeat'i va joriy faoliyati — talaba bo'yicha bitta qator (tarix emas).

    Onlayn = `last_seen` server vaqti bo'yicha `presence.ONLINE_WINDOW` ichida. Qator kesh kabi:
    talaba yoki mavzu o'chirilsa birga o'chadi (CASCADE — qiymati yo'q). Guruh saqlanmaydi:
    talabaning tasdiqlangan a'zoligidan olinadi (guruh almashtirilsa qator ham "ko'chadi").
    """

    student = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="presence",
    )
    kind = models.CharField(_("faoliyat"), max_length=8, choices=PresenceKind.choices)
    topic = models.ForeignKey(
        "courses.Topic",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="+",
        db_index=False,  # pastdagi nomli indeks
    )
    step = models.CharField(_("qadam"), max_length=STEP_MAX_LENGTH, blank=True, default="")
    path = models.CharField(
        _("sahifa"), max_length=PRESENCE_PATH_MAX_LENGTH, blank=True, default=""
    )
    last_seen = models.DateTimeField(_("oxirgi heartbeat"))

    class Meta:
        verbose_name = _("onlayn holat")
        verbose_name_plural = _("onlayn holatlar")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(kind__in=PresenceKind.values), name="monitoring_presence_kind"
            ),
            # Ma'ruza, laboratoriya va test — doim mavzu bilan; mavzusiz faqat "boshqa sahifa".
            models.CheckConstraint(
                condition=Q(kind=PresenceKind.OTHER) | Q(topic__isnull=False),
                name="monitoring_presence_topic",
            ),
            models.CheckConstraint(
                condition=Q(path="") | Q(path__startswith="/"), name="monitoring_presence_path"
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["topic"], name="monitoring_presence_topic_ix"),
        ]

    def __str__(self) -> str:
        return f"{self.student_id} {self.kind} {self.last_seen:%H:%M:%S}"


class ActiveTime(models.Model):
    """MON-11 (#726): talabaning bir kundagi faol vaqti — guruh x mavzu x faoliyat turi bo'yicha.

    Hisob — `apps.monitoring.active_time`; faqat yig'indi, alohida harakatlar saqlanmaydi. Saqlash
    muddati — `ACTIVITY_RETENTION_DAYS` (`purge_old_activity`). Ballga ta'sir qilmaydi.
    """

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="active_times",
        db_index=False,  # unikal cheklov prefiksi qoplaydi
    )
    section = models.ForeignKey(
        "sections.Section", on_delete=models.PROTECT, related_name="+", db_index=False
    )
    topic = models.ForeignKey(
        "courses.Topic",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        db_index=False,
    )
    kind = models.CharField(_("faoliyat"), max_length=8, choices=PresenceKind.choices)
    day = models.DateField(_("kun (Asia/Tashkent)"))
    seconds = models.PositiveIntegerField(_("faol vaqt, s"))

    class Meta:
        verbose_name = _("faol vaqt")
        verbose_name_plural = _("faol vaqtlar")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            # Prefiks (student, day) kunlik yig'indi so'rovini qoplaydi; mavzusiz ("boshqa sahifa")
            # yozuv ham bitta bo'lsin.
            models.UniqueConstraint(
                fields=["student", "day", "section", "topic", "kind"],
                name="monitoring_active_uniq",
                nulls_distinct=False,
            ),
            models.CheckConstraint(
                condition=Q(kind__in=PresenceKind.values), name="monitoring_active_kind"
            ),
            models.CheckConstraint(
                condition=Q(kind=PresenceKind.OTHER) | Q(topic__isnull=False),
                name="monitoring_active_topic",
            ),
            models.CheckConstraint(
                condition=Q(seconds__gt=0, seconds__lte=86_400), name="monitoring_active_seconds"
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["section", "topic"], name="monitoring_active_section"),
            models.Index(fields=["topic"], name="monitoring_active_topic_ix"),
            models.Index(
                fields=["day"], name="monitoring_active_day"
            ),  # muddati o'tganini o'chirish
        ]

    def __str__(self) -> str:
        return f"{self.student_id} {self.day} {self.kind} {self.seconds}s"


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


# --- RPT-03 (#312): faollik hodisalari (kirish/chiqish, sessiya, qurilma, IP, sahifa) ---

PATH_MAX_LENGTH = 200


class ActivityKind(models.TextChoices):
    LOGIN = "login", _("Kirish")
    LOGOUT = "logout", _("Chiqish")
    PAGE_VIEW = "page_view", _("Sahifa ko'rildi")


class UserSession(models.Model):
    """Bitta kirish sessiyasi: qurilma, IP, onlayn vaqt (`last_seen_at - started_at`).

    Sessiya kaliti (bearer credential) saqlanmaydi — faqat SHA-256 xeshi. Saqlash muddati —
    `ACTIVITY_RETENTION_DAYS` (12 oy, SRS 7), `purge_old_activity` vazifasi tozalaydi.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="activity_sessions",
        db_index=False,  # (user, started_at) indeksi yetarli
    )
    session_key_hash = models.CharField(_("sessiya kaliti xeshi"), max_length=64, unique=True)
    ip = models.GenericIPAddressField(_("IP"), null=True, blank=True)
    device = models.CharField(_("qurilma"), max_length=16, default="unknown")
    browser = models.CharField(_("brauzer"), max_length=32, blank=True, default="")
    os = models.CharField(_("operatsion tizim"), max_length=32, blank=True, default="")
    started_at = models.DateTimeField(_("boshlangan"), default=timezone.now)
    last_seen_at = models.DateTimeField(_("oxirgi faollik"), default=timezone.now)
    ended_at = models.DateTimeField(_("tugagan"), null=True, blank=True)

    class Meta:
        verbose_name = _("foydalanuvchi sessiyasi")
        verbose_name_plural = _("foydalanuvchi sessiyalari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(session_key_hash__regex=r"^[0-9a-f]{64}$"),
                name="monitoring_session_key_hash",
            ),
            models.CheckConstraint(
                condition=Q(device__in=["desktop", "mobile", "tablet", "unknown"]),
                name="monitoring_session_device",
            ),
            models.CheckConstraint(
                condition=Q(last_seen_at__gte=F("started_at")),
                name="monitoring_session_seen_after_start",
            ),
            models.CheckConstraint(
                condition=Q(ended_at__isnull=True) | Q(ended_at__gte=F("started_at")),
                name="monitoring_session_end_after_start",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["user", "started_at"], name="monitoring_session_user"),
            models.Index(fields=["last_seen_at"], name="monitoring_session_seen"),
        ]

    def __str__(self) -> str:
        return f"UserSession#{self.pk}"


class ActivityEvent(models.Model):
    """Faollik hodisasi. Paste/tab hodisalari — `labs.LabEvent` da (INT-01, qayta ishlatiladi)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="activity_events",
        db_index=False,  # (user, at) indeksi yetarli
    )
    session = models.ForeignKey(
        UserSession,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="events",
    )
    kind = models.CharField(_("tur"), max_length=16, choices=ActivityKind.choices)
    path = models.CharField(_("sahifa"), max_length=PATH_MAX_LENGTH, blank=True, default="")
    at = models.DateTimeField(_("vaqt"), default=timezone.now)

    class Meta:
        verbose_name = _("faollik hodisasi")
        verbose_name_plural = _("faollik hodisalari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(kind__in=ActivityKind.values), name="monitoring_activity_kind"
            ),
            models.CheckConstraint(
                condition=Q(path="") | Q(path__startswith="/"), name="monitoring_activity_path"
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["user", "at"], name="monitoring_activity_user"),
            models.Index(fields=["at"], name="monitoring_activity_at"),
        ]

    def __str__(self) -> str:
        return f"ActivityEvent#{self.pk} {self.kind}"
