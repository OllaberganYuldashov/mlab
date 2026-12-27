"""Amaliy topshiriqlar (AGR-07; I3-02). Manba — `content/labs/<A##>-<slug>/`.

Yashirin testlar (`TestFile.kind = hidden`) faqat serverda: hech qaysi talaba API'si ularni
qaytarmaydi (AGR-05).
"""

from __future__ import annotations

from typing import Any, ClassVar

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.courses.models import AiMode, Course


class Level(models.TextChoices):
    BASIC = "basic", _("asosiy")
    MEDIUM = "medium", _("o'rta")
    ADVANCED = "advanced", _("ilg'or")


class Assignment(models.Model):
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="assignments", db_index=False
    )
    code = models.CharField(_("kod"), max_length=3)
    title = models.TextField(_("nomi"))
    topic_code = models.CharField(_("mavzu"), max_length=3)
    statement = models.TextField(_("shart (Markdown, {parametr} bilan)"))
    challenge = models.TextField(_("challenge"), blank=True)
    independent = models.TextField(_("mustaqil topshiriq"), blank=True)
    # AI-01 (#563): topshiriqning default AI rejimi; samarali rejim — guruh chegarasi bilan minimum
    # (`sections.settings.effective_ai_mode`). Manba — `assignment.yaml` dagi ixtiyoriy `ai_mode`.
    ai_mode = models.CharField(
        _("AI rejimi"),
        max_length=16,
        choices=AiMode.choices,
        default=AiMode.FULL,
        db_default=AiMode.FULL,
    )

    class Meta:
        verbose_name = _("topshiriq")
        verbose_name_plural = _("topshiriqlar")
        ordering = ("code",)
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["course", "code"], name="grading_assignment_code_uniq"),
            models.CheckConstraint(
                condition=Q(code__regex=r"^A[0-9]{2}$"), name="grading_assignment_code"
            ),
            models.CheckConstraint(
                condition=Q(ai_mode__in=AiMode.values), name="grading_assignment_ai_mode"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.code} {self.title}"


class WorkKind(models.TextChoices):
    """Topshiriq ishi turi (AGR-07, #376)."""

    LAB = "lab", _("amaliy")
    INDEPENDENT = "independent", _("mustaqil")


class AssignmentStep(models.Model):
    assignment = models.ForeignKey(
        Assignment, on_delete=models.CASCADE, related_name="steps", db_index=False
    )
    kind = models.CharField(
        _("turi"),
        max_length=12,
        choices=WorkKind.choices,
        default=WorkKind.LAB,
        db_default=WorkKind.LAB,
    )
    order = models.PositiveSmallIntegerField(_("tartib"))
    key = models.CharField(_("kalit"), max_length=32)
    title = models.TextField(_("sarlavha"))
    points = models.PositiveSmallIntegerField(_("ball"))
    # LAB-13 (#722): 3 ta maslahat ([] - yo'q) va o'xshash namuna ({"code", "explain"} yoki null).
    # Talabaga faqat `apps.grading.hints` orqali, ochilgan qismi boradi.
    hints = models.JSONField(_("maslahatlar"), default=list, db_default=[], blank=True)
    example = models.JSONField(_("o'xshash namuna"), null=True, blank=True)
    # AI-10 (#728): o'qituvchi eslatmasi {"goal", "misconceptions", "outline"} yoki null. Yagona
    # o'quvchi — `apps.tutor.context` (AI provayderi uchun); hech qaysi API javobiga chiqmaydi.
    tutor = models.JSONField(_("ustoz eslatmasi"), null=True, blank=True)

    class Meta:
        verbose_name = _("topshiriq qadami")
        verbose_name_plural = _("topshiriq qadamlari")
        ordering = ("assignment", "kind", "order")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["assignment", "kind", "key"], name="grading_step_key_uniq"
            ),
            # DEFERRED: import qadamlar tartibini almashtirsa, tekshiruv tranzaksiya oxirida.
            models.UniqueConstraint(
                fields=["assignment", "kind", "order"],
                name="grading_step_order_uniq",
                deferrable=models.Deferrable.DEFERRED,
            ),
            models.CheckConstraint(condition=Q(kind__in=WorkKind.values), name="grading_step_kind"),
            models.CheckConstraint(
                condition=Q(points__gte=1, points__lte=100), name="grading_step_points"
            ),
            models.CheckConstraint(
                condition=Q(key__regex=r"^[a-z][a-z0-9_]{0,31}$"), name="grading_step_key"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.assignment_id}/{self.key}"


class Variant(models.Model):
    assignment = models.ForeignKey(
        Assignment, on_delete=models.CASCADE, related_name="variants", db_index=False
    )
    level = models.CharField(_("daraja"), max_length=8, choices=Level.choices)
    number = models.PositiveSmallIntegerField(_("raqam"))
    params = models.JSONField(_("parametrlar"))
    # INT-02: tushunish savollari [{text, options, answer}] — javoblar talabaga ketmaydi.
    questions = models.JSONField(_("tushunish savollari"), default=list, blank=True)

    class Meta:
        verbose_name = _("variant")
        verbose_name_plural = _("variantlar")
        ordering = ("assignment", "level", "number")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["assignment", "level", "number"], name="grading_variant_uniq"
            ),
            models.CheckConstraint(
                condition=Q(level__in=Level.values), name="grading_variant_level"
            ),
            models.CheckConstraint(condition=Q(number__gte=1), name="grading_variant_number"),
        ]

    def __str__(self) -> str:
        return f"{self.assignment_id}/{self.level}-{self.number}"


class TestKind(models.TextChoices):
    __test__ = False  # pytest buni test klassi deb yig'masin

    VISIBLE = "visible", _("ko'rinadigan")
    HIDDEN = "hidden", _("yashirin")


class TestFile(models.Model):
    __test__ = False  # pytest buni test klassi deb yig'masin

    step = models.ForeignKey(
        AssignmentStep, on_delete=models.CASCADE, related_name="tests", db_index=False
    )
    kind = models.CharField(_("turi"), max_length=8, choices=TestKind.choices)
    source = models.TextField(_("Python kodi"))

    class Meta:
        verbose_name = _("test fayli")
        verbose_name_plural = _("test fayllari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["step", "kind"], name="grading_test_uniq"),
            models.CheckConstraint(condition=Q(kind__in=TestKind.values), name="grading_test_kind"),
        ]

    def __str__(self) -> str:
        return f"{self.step_id}/{self.kind}"


class SolutionFile(models.Model):
    """AI-11 (#724): namunaviy yechim shabloni — faqat serverda, `TestFile` (hidden) kabi.

    Yagona o'quvchi — ustoz javobini tekshiruvchi `apps.tutor.guard`. Hech qaysi API, admin sahifasi
    yoki AI so'roviga chiqmaydi. `level` bo'sh — barcha darajalar uchun umumiy (`solution.py`).
    """

    assignment = models.ForeignKey(
        Assignment, on_delete=models.CASCADE, related_name="+", db_index=False
    )
    kind = models.CharField(_("turi"), max_length=12, choices=WorkKind.choices)
    level = models.CharField(_("daraja"), max_length=8, choices=Level.choices, blank=True)
    source = models.TextField(_("Python shabloni"))

    class Meta:
        verbose_name = _("namunaviy yechim")
        verbose_name_plural = _("namunaviy yechimlar")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["assignment", "kind", "level"], name="grading_solution_uniq"
            ),
            models.CheckConstraint(
                condition=Q(kind__in=WorkKind.values), name="grading_solution_kind"
            ),
            models.CheckConstraint(
                condition=Q(level__in=["", *Level.values]), name="grading_solution_level"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.assignment_id}/{self.kind}/{self.level or 'umumiy'}"


class StudentAssignmentStatus(models.TextChoices):
    ASSIGNED = "assigned", _("berilgan")
    # DB CheckConstraint (`grading_student_assignment_status`) va kelgusi I5 baholash oqimi
    # uchun saqlangan; hozircha urinish holati `Submission` da kuzatiladi (olib tashlash
    # migratsiyani talab qiladi).
    SUBMITTED = "submitted", _("topshirilgan")


class LevelSource(models.TextChoices):
    RULE = "rule", _("qoida bo'yicha")
    INSTRUCTOR = "instructor", _("o'qituvchi tanlagan")


class StudentAssignment(models.Model):
    """Talaba x topshiriq (AGR-08, INT-03): daraja va variant bir marta tanlanadi va saqlanadi.

    Variant `apps.grading.variants.assign()` da HMAC bilan tanlanadi, keyin saqlangani ishlatiladi —
    kontentga variant qo'shilsa yoki kalit almashsa ham talabaning varianti o'zgarmaydi.
    `seed` — dataset qismini tanlash uchun (masalan, qatorlar namunasi), variantdan mustaqil.
    """

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="student_assignments",
        db_index=False,
    )
    # PROTECT: talabaga berilgan topshiriq/variant import bilan jim o'chmasin (import xato beradi).
    assignment = models.ForeignKey(
        Assignment, on_delete=models.PROTECT, related_name="student_assignments"
    )
    variant = models.ForeignKey(
        Variant, on_delete=models.PROTECT, related_name="student_assignments"
    )
    level = models.CharField(_("daraja"), max_length=8, choices=Level.choices)
    # ADP-01/02: daraja qoida bo'yicha (birinchi ochilishda) yoki o'qituvchi qo'lda o'zgartirgan.
    level_source = models.CharField(
        _("daraja manbai"), max_length=10, choices=LevelSource.choices, default=LevelSource.RULE
    )
    seed = models.PositiveIntegerField(_("dataset seed"))
    status = models.CharField(
        _("holat"),
        max_length=16,
        choices=StudentAssignmentStatus.choices,
        default=StudentAssignmentStatus.ASSIGNED,
    )
    created_at = models.DateTimeField(_("berilgan vaqt"), default=timezone.now)
    # AGR-10 (#649): o'qituvchi/admin lab'ni talaba kabi ko'rib chiqadi — yozuv o'zining nomida.
    # DB trigger (`grading_sa_preview_staff_only`) faqat xodim rolidagi foydalanuvchiga ruxsat
    # beradi;
    # urinishlar `practice` siyosati bilan, rasmiy hisoblar (`final`, jurnal, faollik, monitoring,
    # halollik) preview yozuvini ham alohida chiqarib tashlaydi.
    preview = models.BooleanField(_("ko'rib chiqish"), default=False, db_default=False)

    class Meta:
        verbose_name = _("talaba topshirig'i")
        verbose_name_plural = _("talaba topshiriqlari")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            # Prefiks (student) FK indeksini ham qoplaydi; ikki tab bir vaqtda ochsa — bitta yozuv.
            models.UniqueConstraint(
                fields=["student", "assignment"], name="grading_student_assignment_uniq"
            ),
            models.CheckConstraint(
                condition=Q(level__in=Level.values), name="grading_student_assignment_level"
            ),
            models.CheckConstraint(
                condition=Q(status__in=StudentAssignmentStatus.values),
                name="grading_student_assignment_status",
            ),
            models.CheckConstraint(
                condition=Q(level_source__in=LevelSource.values),
                name="grading_student_assignment_level_source",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.student_id}/{self.assignment_id} {self.level}"


class SubmissionStatus(models.TextChoices):
    QUEUED = "queued", _("navbatda")
    RUNNING = "running", _("tekshirilmoqda")
    DONE = "done", _("baholandi")
    ERROR = "error", _("xato")


class Understanding(models.TextChoices):
    """INT-02: tushunish savollari holati."""

    NONE = "none", _("savol yo'q")
    PENDING = "pending", _("javob kutilmoqda")
    PASSED = "passed", _("to'g'ri")
    FAILED = "failed", _("noto'g'ri — ball 50 bilan cheklandi")


class SubmissionPolicy(models.TextChoices):
    """ACC-06..08: topshirish paytidagi siyosat (`sections.policy.submission_policy`)."""

    ON_TIME = "on_time", _("o'z vaqtida")
    LATE = "late", _("kechikkan")
    PRACTICE = "practice", _("mashq (rasmiy emas)")


class HintUse(models.Model):
    """LAB-13 (#722): talaba ochgan maslahat. Rasmiy ballga ta'sir qilmaydi.

    `step_key` — FK emas: kontentdan qadam olib tashlansa ham yozuv qoladi. `errors_at` — ochilgan
    paytdagi `LiveStatus.errors_on_step`: keyingi maslahat uchun faqat undan keyingi xatolar
    hisoblanadi.
    """

    student_assignment = models.ForeignKey(
        StudentAssignment,
        on_delete=models.CASCADE,
        related_name="hint_uses",
        db_index=False,  # unikal cheklov prefiksi qoplaydi
    )
    kind = models.CharField(_("turi"), max_length=12, choices=WorkKind.choices)
    step_key = models.CharField(_("qadam"), max_length=32)
    level = models.PositiveSmallIntegerField(_("bosqich"))
    errors_at = models.PositiveIntegerField(_("ochilgandagi xatolar"), default=0)
    at = models.DateTimeField(_("vaqt"), default=timezone.now)

    class Meta:
        verbose_name = _("ochilgan maslahat")
        verbose_name_plural = _("ochilgan maslahatlar")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["student_assignment", "kind", "step_key", "level"],
                name="grading_hint_use_uniq",
            ),
            models.CheckConstraint(
                condition=Q(kind__in=WorkKind.values), name="grading_hint_use_kind"
            ),
            models.CheckConstraint(
                condition=Q(level__gte=1, level__lte=3), name="grading_hint_use_level"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.student_assignment_id}/{self.step_key} {self.level}"


class ExampleUnlock(models.Model):
    """LAB-13 (#765): xatolar orqali ochilgan o'xshash namuna.

    Jonli xatolar sanog'i qadam almashganda 0 ga tushadi, talaba esa ko'rgan namunasini yo'qotmasin.
    Uchala maslahatdan keyin ochilgani yozilmaydi: uni `HintUse` ning o'zi bildiradi.
    """

    student_assignment = models.ForeignKey(
        StudentAssignment,
        on_delete=models.CASCADE,
        related_name="example_unlocks",
        db_index=False,  # unikal cheklov prefiksi qoplaydi
    )
    kind = models.CharField(_("turi"), max_length=12, choices=WorkKind.choices)
    step_key = models.CharField(_("qadam"), max_length=32)
    at = models.DateTimeField(_("vaqt"), default=timezone.now)

    class Meta:
        verbose_name = _("ochilgan namuna")
        verbose_name_plural = _("ochilgan namunalar")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["student_assignment", "kind", "step_key"],
                name="grading_example_unlock_uniq",
            ),
            models.CheckConstraint(
                condition=Q(kind__in=WorkKind.values), name="grading_example_unlock_kind"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.student_assignment_id}/{self.step_key}"


class Submission(models.Model):
    """Topshirilgan kod va uning bahosi (AGR-02, AGR-04, AGR-06; I3-06).

    Holat faqat oldinga: `queued → running → done | error`. Infratuzilma xatosida (sandbox javob
    bermadi) `running → queued` qaytadi va qayta uriniladi; talaba kodi xatosi — `done` (0 ball).
    Worker `MAX_ATTEMPTS` marta o'lsa — `error/worker_lost` (#410).
    Har urinish alohida yozuv (AGR-06): eng yuqori ball — I3-08.
    """

    student_assignment = models.ForeignKey(
        StudentAssignment,
        on_delete=models.PROTECT,
        related_name="submissions",
        db_index=False,  # (student_assignment, created_at) indeksi prefiks sifatida qoplaydi
    )
    kind = models.CharField(
        _("turi"),
        max_length=12,
        choices=WorkKind.choices,
        default=WorkKind.LAB,
        db_default=WorkKind.LAB,
    )
    code = models.TextField(_("kod"))
    status = models.CharField(
        _("holat"),
        max_length=8,
        choices=SubmissionStatus.choices,
        default=SubmissionStatus.QUEUED,
    )
    score = models.PositiveSmallIntegerField(_("ball"), null=True, blank=True)
    result = models.JSONField(_("natija"), null=True, blank=True)
    error = models.CharField(_("infratuzilma xatosi"), max_length=32, blank=True)
    attempts = models.PositiveSmallIntegerField(_("urinishlar"), default=0)
    policy = models.CharField(
        _("siyosat"),
        max_length=8,
        choices=SubmissionPolicy.choices,
        default=SubmissionPolicy.ON_TIME,
    )
    # Topshirish paytidagi jarima foizi (keyin kurs sozlamasi o'zgarsa ham ball o'zgarmaydi).
    penalty_percent = models.PositiveSmallIntegerField(_("kechikish jarimasi, %"), default=0)
    # ACC-07: jarimadan keyingi ball, Decimal(5,2) (float yo'q). Rasmiy — faqat policy != practice.
    final_score = models.DecimalField(
        _("yakuniy ball"), max_digits=5, decimal_places=2, null=True, blank=True
    )
    # INT-02: baholangach 2 ta savol (variant savollari indekslari), javoblar va holat.
    understanding = models.CharField(
        _("tushunish"), max_length=8, choices=Understanding.choices, default=Understanding.NONE
    )
    questions = models.JSONField(_("berilgan savollar"), null=True, blank=True)
    # AGR-05 (#409): berilgan savollar nusxasi [{text, options, answer}] — daraja almashsa yoki
    # kontent qayta import qilinsa ham urinish o'sha savollar bilan baholanadi. Null — #409 dan
    # oldingi yozuv: `asked_questions()` variantdan indeks bo'yicha (chegarasi tekshirilib) oladi.
    question_snapshot = models.JSONField(_("savollar nusxasi"), null=True, blank=True)
    answers = models.JSONField(_("javoblar"), null=True, blank=True)
    answered_at = models.DateTimeField(_("javob vaqti"), null=True, blank=True)
    # AGR-05, INT-04 (#211): koddagi "hook" naqshlari (`code_flags.FLAGS`) — faqat belgi, ballsiz.
    # db_default: deploy paytida eski kod nusxasi ustunsiz INSERT qilsa ham NOT NULL buzilmaydi.
    code_flags = models.JSONField(_("kod belgilari"), default=list, db_default=[], blank=True)
    created_at = models.DateTimeField(_("topshirilgan"), default=timezone.now)
    started_at = models.DateTimeField(_("boshlangan"), null=True, blank=True)
    finished_at = models.DateTimeField(_("tugagan"), null=True, blank=True)
    # #410: sweeper (`service.requeue_stale`) yoki retry oxirgi marta navbatga qo'ygan vaqt —
    # bir yozuv `REQUEUE_INTERVAL` dan tez-tez qayta yuborilmaydi.
    requeued_at = models.DateTimeField(_("qayta navbatga qo'yilgan"), null=True, blank=True)

    class Meta:
        verbose_name = _("topshirish")
        verbose_name_plural = _("topshirishlar")
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["student_assignment", "created_at"], name="grading_submission_sa_created"
            ),
            models.Index(
                fields=["student_assignment", "kind", "created_at"],
                name="grading_submission_sa_kind",
            ),
            # Navbat uzunligi va "osilib qolgan" yozuvlarni qayta navbatga qo'yish uchun.
            models.Index(
                fields=["created_at"],
                name="grading_submission_pending",
                condition=Q(status__in=["queued", "running"]),
            ),
        ]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(kind__in=WorkKind.values), name="grading_submission_kind"
            ),
            models.CheckConstraint(
                condition=Q(status__in=SubmissionStatus.values), name="grading_submission_status"
            ),
            models.CheckConstraint(
                condition=Q(score__isnull=True) | Q(score__lte=100),
                name="grading_submission_score",
            ),
            models.CheckConstraint(
                condition=~Q(status="done")
                | Q(score__isnull=False, result__isnull=False, finished_at__isnull=False),
                name="grading_submission_done_complete",
            ),
            models.CheckConstraint(
                condition=~Q(status="error") | (Q(finished_at__isnull=False) & ~Q(error="")),
                name="grading_submission_error_reason",
            ),
            models.CheckConstraint(
                condition=~Q(status="running") | Q(started_at__isnull=False),
                name="grading_submission_running_started",
            ),
            models.CheckConstraint(
                condition=Q(policy__in=SubmissionPolicy.values), name="grading_submission_policy"
            ),
            models.CheckConstraint(
                condition=Q(penalty_percent__lte=100), name="grading_submission_penalty"
            ),
            models.CheckConstraint(
                condition=Q(final_score__isnull=True) | Q(final_score__gte=0, final_score__lte=100),
                name="grading_submission_final_score",
            ),
            models.CheckConstraint(
                condition=~Q(status="done") | Q(final_score__isnull=False),
                name="grading_submission_done_final",
            ),
            models.CheckConstraint(
                condition=Q(understanding__in=Understanding.values),
                name="grading_submission_understanding",
            ),
            models.CheckConstraint(
                condition=Q(understanding__in=["none", "pending"])
                | Q(answers__isnull=False, answered_at__isnull=False),
                name="grading_submission_answered",
            ),
            # AGR-02, AGR-07: bir turdagi ishda bir vaqtda bitta ochiq urinish.
            models.UniqueConstraint(
                fields=["student_assignment", "kind"],
                condition=Q(status__in=["queued", "running"]),
                name="grading_submission_one_open",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.pk} {self.status}"

    def asked_questions(self) -> list[dict[str, Any]] | None:
        """INT-02: talabaga berilgan savollar (to'g'ri javob bilan) yoki None.

        Nusxa bo'lmasa (#409 dan oldingi yozuv) — joriy variantdan indeks bo'yicha; indeks
        chegaradan chiqsa (variant almashgan) — None: savol taxmin qilinmaydi.
        """
        if self.question_snapshot is not None:
            return list(self.question_snapshot)
        if not self.questions:
            return None
        pool = self.student_assignment.variant.questions
        if not all(type(i) is int and 0 <= i < len(pool) for i in self.questions):
            return None
        return [pool[i] for i in self.questions]


class FinalGrade(models.Model):
    """GRD-03 (#303): o'qituvchi tasdiqlagan yoki sabab bilan o'zgartirgan yakuniy ball."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="final_grades",
        db_index=False,
    )
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="final_grades")
    section = models.ForeignKey(
        "sections.Section", on_delete=models.PROTECT, related_name="final_grades"
    )
    recommended_score = models.DecimalField(_("tavsiya ball"), max_digits=5, decimal_places=2)
    confirmed_score = models.DecimalField(_("tasdiqlangan ball"), max_digits=5, decimal_places=2)
    reason = models.CharField(_("sabab"), max_length=500, blank=True, default="")
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="confirmed_final_grades",
    )
    confirmed_at = models.DateTimeField(_("tasdiqlangan vaqt"), auto_now=True)

    class Meta:
        verbose_name = _("tasdiqlangan yakuniy ball")
        verbose_name_plural = _("tasdiqlangan yakuniy ballar")
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["student", "course"], name="grading_final_grade_uniq"),
            models.CheckConstraint(
                condition=Q(recommended_score__gte=0, recommended_score__lte=100),
                name="grading_final_grade_recommended_range",
            ),
            models.CheckConstraint(
                condition=Q(confirmed_score__gte=0, confirmed_score__lte=100),
                name="grading_final_grade_confirmed_range",
            ),
            models.CheckConstraint(
                condition=Q(confirmed_score=F("recommended_score")) | Q(reason__regex=r"\S"),
                name="grading_final_grade_override_reason",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.student_id}/{self.course_id}: {self.confirmed_score}"
