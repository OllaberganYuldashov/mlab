"""AI-10, AI-11 (#728, #724): ustoz javobini talabaga ko'rsatishdan oldin tekshirish.

`build` va `limits` (so'rov thread'i) talabaning topshirig'i uchun yechim barmoq izlari va yordam
darajasi chegaralarini tayyorlaydi; `generate` (AI pool thread'i, DB'siz) provayderni chaqiradi va
javobni tekshiradi (`_check`): JSON shakli, daraja, kod qatorlari soni, yechim rejasining takrori
va yechimga o'xshashlik. O'tmasa — bir marta qattiqroq ko'rsatma bilan qayta so'raladi; yana
o'tmasa, vaqt qolmasa yoki provayder xato bersa — tayyor maslahat (`Limits.fallback`). Yechim matni
provayderga ham, logga ham ketmaydi; logda faqat rad etish sababi (`Reply.rejected`).

O'qituvchi eslatmasidan (#766) faqat `outline` — yechim rejasi — to'siladi: undan `OUTLINE_WORDS`
ta ketma-ket so'z, qisqaroq reja esa butunicha takrorlansa. `goal` va `misconceptions` ochiq: qadam
maqsadini va keng tarqalgan xatoni tushuntirish ustozning ishi, ularni to'sish oddiy javobni ham
rad etardi. Boshqa so'zlar bilan aytilgan reja bu yerda ushlanmaydi — uni daraja va kod chegarasi
cheklaydi.
"""

from __future__ import annotations

import json
import logging
import re
import time
from dataclasses import dataclass, replace
from typing import NamedTuple

from django.conf import settings

from apps.accounts.models import User
from apps.courses.models import Topic
from apps.grading.models import Assignment, SolutionFile, StudentAssignment, Variant
from apps.grading.views_student import render_statement
from apps.tutor import ladder, leak, prompts
from apps.tutor.context import Situation
from apps.tutor.providers import TOTAL_TIMEOUT, AiUnavailable, Provider, TutorPrompt

logger = logging.getLogger("mlab.tutor")

MIN_RETRY_BUDGET = 3.0  # s: bundan kam qolsa qayta so'ralmaydi
SAFE_ANSWER = (
    "Bu savolga tayyor kod bilan javob bera olmayman — yechimni o'zingiz topishingiz muhim. "
    "Topshiriqning qaysi qadamida to'xtaganingizni va nima kutib, nima olganingizni yozing: "
    "shu qadamdagi tushunchani birga ko'rib chiqamiz."
)


READY_HINT = "Tayyor maslahat: {hint}"
TEXT_CODE_LINES = 2  # 4-darajadan pastda matn ichida bundan ko'p kod qatori bo'lmaydi
OUTLINE_WORDS = 6  # yechim rejasidan shuncha ketma-ket so'z chiqsa — takror
OUTLINE_MIN_WORDS = 3  # bundan qisqa reja tekshirilmaydi: bitta atama har javobni to'sib qo'yardi
_WORD = re.compile(r"[^\W_]+")
# U+02BB, U+02BC kabi belgilar regex uchun harf: `bo\u02bbsh` ham `bo'sh` kabi bo'linsin.
_LETTER_APOSTROPHES = dict.fromkeys(range(0x02B9, 0x02C0), "'")


@dataclass(frozen=True)
class Guard:
    solutions: tuple[frozenset[int], ...]
    own_code: str
    threshold: float

    def score(self, answer: str) -> float:
        return leak.score(answer, self.solutions, self.own_code)


@dataclass(frozen=True)
class Limits:
    """AI-10: shu so'rovda ustozga ruxsat etilgan chegara va model bajarmasa beriladigan javob."""

    level: int
    own_code: str = ""
    fallback: str = SAFE_ANSWER
    outline: frozenset[tuple[str, ...]] = frozenset()  # yechim rejasining so'z bo'laklari


@dataclass(frozen=True)
class Reply:
    """`leak_score` — modelning eng yomon javobi bo'yicha; `None` — solishtirilmagan.

    `blocked` — talaba modelning birinchi javobini ko'rmagan; `rejected` — rad etish sabablari.
    """

    answer: str
    leak_score: float | None = None
    blocked: bool = False
    calls: int = 1
    rejected: tuple[str, ...] = ()


class _Verdict(NamedTuple):
    answer: str
    score: float | None
    problem: str | None  # format | level | code | outline | leak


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


def limits(situation: Situation, own_code: str) -> Limits:
    task = situation.task
    fallback, outline = SAFE_ANSWER, frozenset[tuple[str, ...]]()
    if task is not None:
        if task.ready_hint:
            fallback = READY_HINT.format(hint=task.ready_hint)
        if task.notes is not None:
            # Talaba allaqachon ko'rgan jumlalar (shart, maslahat) takror hisoblanmaydi.
            size = min(OUTLINE_WORDS, len(_words(task.notes.outline)))
            if size >= OUTLINE_MIN_WORDS:
                known = "\n".join((task.statement, *task.opened_hints, task.first_hint))
                outline = _shingles(task.notes.outline, size) - _shingles(known, size)
    return Limits(situation.help.level, own_code, fallback, outline)


def generate(provider: Provider, prompt: TutorPrompt, guard: Guard | None, limits: Limits) -> Reply:
    """Provayder chaqiruvi (ko'pi bilan 2 ta) va tekshiruv; hammasi `TOTAL_TIMEOUT` ichida."""
    deadline = time.monotonic() + TOTAL_TIMEOUT
    first = _check(provider.answer(prompt), guard, limits)
    if first.problem is None:
        return Reply(first.answer, first.score)
    left = deadline - time.monotonic()
    rejected: tuple[str, ...] = (first.problem,)
    if left < MIN_RETRY_BUDGET:
        return Reply(limits.fallback, first.score, blocked=True, rejected=rejected)
    strict = replace(prompt, system=prompt.system + prompts.strict_retry(limits.level))
    try:
        raw = provider.answer(strict, budget=left)
    except AiUnavailable:  # birinchi javob olingan va pulli: xato emas, tayyor javob
        return Reply(limits.fallback, first.score, blocked=True, calls=2, rejected=rejected)
    second = _check(raw, guard, limits)
    worst = max((v.score for v in (first, second) if v.score is not None), default=None)
    if second.problem is None:
        return Reply(second.answer, worst, blocked=True, calls=2, rejected=rejected)
    rejected += (second.problem,)
    return Reply(limits.fallback, worst, blocked=True, calls=2, rejected=rejected)


def _check(raw: str, guard: Guard | None, limits: Limits) -> _Verdict:
    parsed = _parse(raw)
    if parsed is None:
        return _Verdict("", None, "format")
    answer, code, level_used = parsed
    score = None if guard is None else guard.score(answer)
    lines = leak.code_lines(answer, limits.own_code)
    allowed = ladder.CODE_LINES[limits.level]
    problem = None
    if guard is not None and score is not None and score >= guard.threshold:
        problem = "leak"
    elif level_used > limits.level:
        problem = "level"
    elif (code and not allowed) or lines > (allowed or TEXT_CODE_LINES):
        problem = "code"
    elif _repeats(limits.outline, answer):
        problem = "outline"
    return _Verdict(answer, score, problem)


def _parse(raw: str) -> tuple[str, str, int] | None:
    """Model JSON'i -> (talabaga matn, `code`, `level_used`); sxemaga mos kelmasa — `None`."""
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict):
        return None
    reply, level = data.get("reply"), data.get("level_used")
    code, question = data.get("code") or "", data.get("next_question") or ""
    if not isinstance(reply, str) or not reply.strip() or type(level) is not int:
        return None
    if not isinstance(code, str) or not isinstance(question, str):
        return None
    # Model `code` ni o'zi ``` bilan o'rasa — ikki qavat blok bo'lmasin.
    code = "\n".join(line for line in code.splitlines() if not line.lstrip().startswith("```"))
    code, question = code.strip("\n"), question.strip()
    parts = [reply.strip()]
    if code.strip():
        parts.append(f"```python\n{code}\n```")
    if question and question not in reply:
        parts.append(question)
    answer = "\n\n".join(parts).replace("\x00", "")  # PostgreSQL matnda NUL belgini qabul qilmaydi
    return answer, code.strip(), level


def _repeats(outline: frozenset[tuple[str, ...]], answer: str) -> bool:
    """Bo'laklar uzunligi bir xil (`limits`): javob ham shu uzunlikda bo'linadi."""
    return bool(outline) and bool(outline & _shingles(answer, len(next(iter(outline)))))


def _words(text: str) -> list[str]:
    return _WORD.findall(text.translate(_LETTER_APOSTROPHES).lower())


def _shingles(text: str, size: int) -> frozenset[tuple[str, ...]]:
    words = _words(text)
    return frozenset(tuple(words[i : i + size]) for i in range(len(words) - size + 1))
