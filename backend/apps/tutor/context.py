"""AI-10 (#728): ustoz nimani biladi — topshiriq, joriy qadam, urinishlar va o'qituvchi eslatmasi.

Faqat server yig'adi. Talaba topshiriqni hali ochmagan bo'lsa (`StudentAssignment` yo'q) shart ham,
qadam ham qo'shilmaydi: ustoz yopiq laboratoriyaning shartini aytib qo'ymasin.

Kim ko'radi:
- shart, qadam nomi, **ochilgan** maslahatlar — talaba allaqachon ko'rgan;
- `Notes` (o'qituvchi eslatmasi) — faqat AI provayderi. Hech qaysi API maydoniga va logga
  yozilmaydi. Model javobida `outline` (yechim rejasi) takrorlansa `guard` javobni to'sadi; `goal`
  va `misconceptions` ni ustoz tushuntirishda ishlatishi mumkin, ya'ni talabaga yetib borishi
  mumkin (#766) — ularga yechim yozilmaydi (`docs/SECURITY.md`);
- oldingi savol-javoblar — shu talabaning o'ziniki, AI-04 bo'yicha qayta tozalanadi.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from apps.accounts.models import User
from apps.courses.models import AiMode, Topic
from apps.grading.models import (
    Assignment,
    AssignmentStep,
    HintUse,
    StudentAssignment,
    WorkKind,
)
from apps.grading.views_student import render_statement
from apps.monitoring.models import LiveStatus
from apps.sections.models import Section
from apps.tutor import ladder
from apps.tutor.models import TutorOutcome, TutorRequest
from apps.tutor.privacy import redact

MAX_STATEMENT = 4_000  # belgi
HISTORY = 3
HISTORY_WINDOW = timedelta(minutes=30)
MAX_PAST_QUESTION = 300  # belgi
MAX_PAST_ANSWER = 600  # belgi


@dataclass(frozen=True)
class Notes:
    """O'qituvchi eslatmasi (`tutor.yaml`): `repr` da ham matn ko'rinmaydi.

    Javobda faqat `outline` to'siladi, qolgan ikkisi ochiq hisoblanadi (sababi — `guard`).
    """

    goal: str = field(repr=False)
    misconceptions: tuple[str, ...] = field(default=(), repr=False)
    outline: str = field(default="", repr=False)


@dataclass(frozen=True)
class Task:
    title: str
    statement: str
    step_key: str = ""
    step_title: str = ""
    minutes: int = 0
    errors: int = 0
    opened_hints: tuple[str, ...] = ()
    first_hint: str = ""  # doim ochiq (LAB-13) — ochilmagan bo'lsa ham ko'rsatish mumkin
    notes: Notes | None = None

    @property
    def ready_hint(self) -> str:
        """Model javobi yaramasa beriladigan maslahat: talabaga ochiq bo'lgan eng oxirgisi."""
        return self.opened_hints[-1] if self.opened_hints else self.first_hint


@dataclass(frozen=True)
class Situation:
    help: ladder.Help
    task: Task | None = None


def situation(
    student: User,
    section: Section,
    topic: Topic,
    mode: AiMode,
    now: datetime,
    step_key: str | None = None,
) -> Situation:
    """`step_key` — brauzer aytgan qadam; noma'lum bo'lsa jonli holatdagi qadam olinadi."""
    assignment = Assignment.objects.filter(course_id=topic.course_id, topic_code=topic.code).first()
    if assignment is None:
        return Situation(ladder.without_lab(mode))
    record = (
        StudentAssignment.objects.filter(student=student, assignment=assignment)
        .select_related("variant")
        .first()
    )
    if record is None:
        return Situation(ladder.help_level(mode, 0, None, now))
    live = (
        LiveStatus.objects.filter(student=student, section=section, topic=topic)
        .only("step", "step_since", "errors_on_step")
        .first()
    )
    step = _step(assignment, (step_key, live.step if live else None))
    errors, since = 0, None
    if live is not None and step is not None and live.step == step.key:
        errors, since = live.errors_on_step, live.step_since
    task = Task(
        title=assignment.title,
        statement=render_statement(assignment.statement, record.variant.params)[:MAX_STATEMENT],
    )
    if step is not None:
        task = Task(
            title=task.title,
            statement=task.statement,
            step_key=step.key,
            step_title=step.title,
            minutes=0 if since is None else max(0, int((now - since).total_seconds() // 60)),
            errors=errors,
            opened_hints=_opened(record, step),
            first_hint=step.hints[0] if step.hints else "",
            notes=_notes(step),
        )
    return Situation(ladder.help_level(mode, errors, since, now), task)


def _step(assignment: Assignment, keys: Iterable[str | None]) -> AssignmentStep | None:
    """Birinchi mavjud kalit. Bir kalit ikkala ish turida bo'lsa — amaliy topshiriqniki."""
    steps: dict[str, AssignmentStep] = {}
    for step in AssignmentStep.objects.filter(assignment=assignment):
        if step.key not in steps or step.kind == WorkKind.LAB:
            steps[step.key] = step
    return next((steps[key] for key in keys if key and key in steps), None)


def _opened(record: StudentAssignment, step: AssignmentStep) -> tuple[str, ...]:
    levels = (
        HintUse.objects.filter(student_assignment=record, kind=step.kind, step_key=step.key)
        .order_by("level")
        .values_list("level", flat=True)
    )
    return tuple(step.hints[level - 1] for level in levels if level <= len(step.hints))


def _notes(step: AssignmentStep) -> Notes | None:
    if not step.tutor:
        return None
    return Notes(
        goal=step.tutor["goal"],
        misconceptions=tuple(step.tutor["misconceptions"]),
        outline=step.tutor["outline"],
    )


def history(
    student: User, topic: Topic, others: Iterable[str], now: datetime
) -> tuple[tuple[str, str], ...]:
    """Shu mavzudagi oxirgi savol-javoblar, eskisidan yangisiga; qisqartirilgan va tozalangan."""
    names = tuple(others)
    rows = TutorRequest.objects.filter(
        student=student,
        topic=topic,
        outcome=TutorOutcome.OK,
        created_at__gt=now - HISTORY_WINDOW,
    ).order_by("-created_at", "-id")[:HISTORY]
    # Avval tozalanadi, keyin kesiladi: kesilgan ism yarmi bilan o'tib ketmasin.
    return tuple(
        (
            redact(row.question, student, names)[:MAX_PAST_QUESTION],
            redact(row.answer, student, names)[:MAX_PAST_ANSWER],
        )
        for row in reversed(rows)
    )
