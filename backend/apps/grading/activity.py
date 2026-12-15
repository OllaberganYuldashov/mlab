"""Faollik balli (GRD-02; I5-03, #302): qatnashish, muddatida topshirish va muntazamlik.

Faollik foizi — mavjud qismlarning teng vaznli o'rtachasi (har biri 0..1):

- **Qatnashish** — guruhda o'tkazilgan kirish oynalaridan talaba qatnashganlari ulushi.
  O'tkazilgan oyna: `AccessWindow` (yopiq rejim emas, `opens_at <= hozir`) yoki guruhning biror
  a'zosi shu mavzuda `on_time` topshirgan (o'qituvchi oynani "Yopiq" qilganda vaqtlari o'chadi —
  bu belgi tarixni saqlaydi). Hali tugamagan oyna faqat talaba qatnashgan bo'lsa hisobga kiradi
  (davom etayotgan dars ballni tushirmaydi). Qatnashgan: shu mavzuda `on_time` topshiruvi bor
  (siyosat topshirish paytida oyna ochiqligini qayd qiladi) yoki laboratoriyada ishlagan
  (`LiveStatus` yozuvi).
- **Muddatida topshirish** — talaba rasmiy topshirgan (on_time yoki late) har topshiriq bo'yicha
  kamida bitta `on_time` topshiruv borligi ulushi. Topshirilmagan ish bu yerda emas — amaliy
  va mustaqil komponentlarda hisoblanadi.
- **Muntazamlik** — guruhda birinchi oyna o'tkazilgan haftadan joriy haftagacha (dushanbadan,
  `TIME_ZONE` bo'yicha) haftalardan talaba faol bo'lganlari ulushi: istalgan topshiruv
  (mashq ham) yoki mavzu testiga urinish.

Qismning maxraji 0 bo'lsa (masalan, hali rasmiy topshiruv yo'q) — u o'rtachaga kirmaydi.
Hech qaysi qism mavjud bo'lmasa (talaba guruhda emas yoki guruhda hali oyna o'tkazilmagan) —
`available=False`. So'rovlar soni talabalar soniga bog'liq emas (ko'pi bilan 6 ta).
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from fractions import Fraction

from django.db.models import Min
from django.utils import timezone

from apps.courses.models import Course, QuizAttempt
from apps.grading.models import Submission, SubmissionPolicy
from apps.monitoring.models import LiveStatus
from apps.sections.models import AccessWindow, Membership, MembershipStatus, WindowMode


@dataclass(frozen=True)
class Activity:
    attendance: Fraction | None
    on_time: Fraction | None
    regularity: Fraction | None

    @property
    def available(self) -> bool:
        return self.ratio is not None

    @property
    def ratio(self) -> Fraction | None:
        parts = [p for p in (self.attendance, self.on_time, self.regularity) if p is not None]
        if not parts:
            return None
        return sum(parts, Fraction(0)) / len(parts)


UNAVAILABLE = Activity(attendance=None, on_time=None, regularity=None)


def _week(moment: datetime) -> date:
    day = timezone.localtime(moment).date()
    return day - timedelta(days=day.weekday())


def _weeks_between(start: date, end: date) -> int:
    return max((end - start).days // 7 + 1, 1)


def activity_many(
    course: Course, student_ids: Iterable[int], *, now: datetime | None = None
) -> dict[int, Activity]:
    now = now or timezone.now()
    ids = list(dict.fromkeys(student_ids))
    section_of = dict(
        Membership.objects.filter(
            student_id__in=ids, section__course=course, status=MembershipStatus.APPROVED
        ).values_list("student_id", "section_id")
    )
    if not section_of:
        return dict.fromkeys(ids, UNAVAILABLE)
    sections = set(section_of.values())

    # guruh -> {mavzu kodi: oyna tugaganmi}; guruh -> birinchi oyna vaqti.
    finished: dict[int, dict[str, bool]] = defaultdict(dict)
    first_open: dict[int, datetime] = {}
    windows = (
        AccessWindow.objects.filter(section_id__in=sections, opens_at__lte=now)
        .exclude(mode=WindowMode.CLOSED)
        .values_list("section_id", "topic__code", "opens_at", "closes_at")
    )
    for section_id, code, opens_at, closes_at in windows:
        finished[section_id][code] = closes_at is not None and closes_at <= now
        if opens_at is None:  # filtr `opens_at <= hozir` — bo'lmaydi, mypy uchun
            continue
        if section_id not in first_open or opens_at < first_open[section_id]:
            first_open[section_id] = opens_at
    held_by_members = (
        Submission.objects.filter(
            policy=SubmissionPolicy.ON_TIME,
            student_assignment__assignment__course=course,
            student_assignment__preview=False,
            student_assignment__student__memberships__section_id__in=sections,
            student_assignment__student__memberships__status=MembershipStatus.APPROVED,
        )
        .values(
            "student_assignment__student__memberships__section_id",
            "student_assignment__assignment__topic_code",
        )
        .order_by()
        .annotate(first=Min("created_at"))
        .values_list(
            "student_assignment__student__memberships__section_id",
            "student_assignment__assignment__topic_code",
            "first",
        )
    )
    for section_id, code, created_at in held_by_members:
        finished[section_id].setdefault(code, True)
        if section_id not in first_open or created_at < first_open[section_id]:
            first_open[section_id] = created_at

    attended: dict[int, set[str]] = defaultdict(set)
    official: dict[int, set[tuple[int, str]]] = defaultdict(set)
    punctual: dict[int, set[tuple[int, str]]] = defaultdict(set)
    active_weeks: dict[int, set[date]] = defaultdict(set)
    submissions = Submission.objects.filter(
        student_assignment__student_id__in=section_of.keys(),
        student_assignment__assignment__course=course,
        student_assignment__preview=False,  # AGR-10: ko'rib chiqish faollik emas
    ).values_list(
        "student_assignment__student_id",
        "student_assignment__assignment_id",
        "student_assignment__assignment__topic_code",
        "kind",
        "policy",
        "created_at",
    )
    for student_id, assignment_id, code, kind, policy, created_at in submissions:
        active_weeks[student_id].add(_week(created_at))
        if policy == SubmissionPolicy.PRACTICE:
            continue
        official[student_id].add((assignment_id, kind))
        if policy == SubmissionPolicy.ON_TIME:
            punctual[student_id].add((assignment_id, kind))
            attended[student_id].add(code)
    quizzes = QuizAttempt.objects.filter(
        student_id__in=section_of.keys(), topic__course=course, preview=False
    ).values_list("student_id", "started_at")
    for student_id, started_at in quizzes:
        active_weeks[student_id].add(_week(started_at))
    lab_visits = LiveStatus.objects.filter(
        student_id__in=section_of.keys(), section_id__in=sections
    ).values_list("student_id", "section_id", "topic__code")
    for student_id, section_id, code in lab_visits:
        if section_of.get(student_id) == section_id:
            attended[student_id].add(code)

    this_week = _week(now)
    result: dict[int, Activity] = {}
    for student_id in ids:
        own_section = section_of.get(student_id)
        if own_section is None or own_section not in first_open:
            result[student_id] = UNAVAILABLE
            continue
        mine = attended[student_id]
        held = [code for code, done in finished[own_section].items() if done or code in mine]
        start = _week(first_open[own_section])
        weeks = {w for w in active_weeks[student_id] if start <= w <= this_week}
        result[student_id] = Activity(
            attendance=Fraction(sum(1 for code in held if code in mine), len(held))
            if held
            else None,
            on_time=Fraction(len(punctual[student_id]), len(official[student_id]))
            if official[student_id]
            else None,
            regularity=Fraction(len(weeks), _weeks_between(start, this_week)),
        )
    return result
