"""AI-11 (#724): ustoz javobini talabaga ko'rsatishdan oldin tekshirish — qaysi yechim bilan.

`build` (so'rov thread'i, DB) talabaning topshirig'i uchun yechim barmoq izlarini tayyorlaydi;
`generate` (AI pool thread'i, DB'siz) provayderni chaqiradi va javobni tekshiradi:
sizmagan — o'zi; sizgan — bir marta qattiqroq ko'rsatma bilan qayta so'raladi; yana sizsa, vaqt
qolmasa yoki provayder xato bersa — `SAFE_ANSWER`. Yechim matni provayderga ham, logga ham ketmaydi.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, replace

from django.conf import settings

from apps.accounts.models import User
from apps.courses.models import Topic
from apps.grading.models import Assignment, SolutionFile, StudentAssignment, Variant
from apps.grading.views_student import render_statement
from apps.tutor import leak, prompts
from apps.tutor.providers import TOTAL_TIMEOUT, AiUnavailable, Provider, TutorPrompt

logger = logging.getLogger("mlab.tutor")

MIN_RETRY_BUDGET = 3.0  # s: bundan kam qolsa qayta so'ralmaydi
SAFE_ANSWER = (
    "Bu savolga tayyor kod bilan javob bera olmayman — yechimni o'zingiz topishingiz muhim. "
    "Topshiriqning qaysi qadamida to'xtaganingizni va nima kutib, nima olganingizni yozing: "
    "shu qadamdagi tushunchani birga ko'rib chiqamiz."
)


@dataclass(frozen=True)
class Guard:
    solutions: tuple[frozenset[int], ...]
    own_code: str
    threshold: float

    def score(self, answer: str) -> float:
        return leak.score(answer, self.solutions, self.own_code)


@dataclass(frozen=True)
class Reply:
    """`leak_score` — modelning eng yomon javobi bo'yicha; `None` — solishtirilmagan."""

    answer: str
    leak_score: float | None = None
    blocked: bool = False
    calls: int = 1


def build(student: User, topic: Topic, own_code: str) -> Guard | None:
    """Talabaning varianti bo'yicha yechimlar (amaliy va mustaqil); lab yoki yechim yo'q — `None`.

    Topshiriq hali ochilmagan (variant berilmagan) bo'lsa — barcha darajalarning yechimlari:
    talaba savolni topshiriqni ochishdan oldin berib tekshiruvni chetlab o'tolmasin.
    """
    assignment = Assignment.objects.filter(course_id=topic.course_id, topic_code=topic.code).first()
    if assignment is None:
        return None
    files = list(SolutionFile.objects.filter(assignment=assignment))
    if not files:
        logger.warning("tutor.solution_missing", extra={"lab": assignment.code})
        return None
    record = (
        StudentAssignment.objects.filter(student=student, assignment=assignment)
        .select_related("variant")
        .first()
    )
    if record is not None:
        variants = [record.variant]
    else:
        variants = list(
            Variant.objects.filter(assignment=assignment)
            .order_by("level", "number")
            .distinct("level")
        )
    prints: set[frozenset[int]] = set()
    for variant in variants:
        for kind in {f.kind for f in files}:
            by_level = {f.level: f.source for f in files if f.kind == kind}
            source = by_level.get(variant.level, by_level.get(""))
            if source is not None:
                prints.add(leak.fingerprints(render_statement(source, variant.params)))
    return Guard(tuple(prints), own_code, settings.AI_LEAK_THRESHOLD)


def generate(provider: Provider, prompt: TutorPrompt, guard: Guard | None) -> Reply:
    """Provayder chaqiruvi (ko'pi bilan 2 ta) va tekshiruv; hammasi `TOTAL_TIMEOUT` ichida."""
    deadline = time.monotonic() + TOTAL_TIMEOUT
    answer = provider.answer(prompt)
    if guard is None:
        return Reply(answer)
    first = guard.score(answer)
    if first < guard.threshold:
        return Reply(answer, first)
    left = deadline - time.monotonic()
    if left < MIN_RETRY_BUDGET:
        return Reply(SAFE_ANSWER, first, blocked=True)
    strict = replace(prompt, system=prompt.system + prompts.STRICT_RETRY)
    try:
        second = provider.answer(strict, budget=left)
    except AiUnavailable:  # birinchi javob olingan va pulli: xato emas, xavfsiz javob
        return Reply(SAFE_ANSWER, first, blocked=True, calls=2)
    again = guard.score(second)
    worst = max(first, again)
    if again < guard.threshold:
        return Reply(second, worst, blocked=True, calls=2)
    return Reply(SAFE_ANSWER, worst, blocked=True, calls=2)
