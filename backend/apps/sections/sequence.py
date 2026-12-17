"""Qat'iy ketma-ketlik (ACC-13, #571): ma'ruza → laboratoriya → test → keyingi mavzu.

Guruh sozlamasi `Section.strict_sequence` (default o'chiq). Yoqilganda:
- mavzu ma'ruzasi oxirigacha ko'rilmaguncha uning laboratoriyasi yopiq (`lecture`);
- laboratoriya topshirilmaguncha mavzu testi yopiq (`lab`); laboratoriyasiz mavzuda —
  ma'ruza → test;
- N-mavzu (ma'ruza, laboratoriya, test) yakunlanmaguncha N+1-mavzu butunlay yopiq
  (`previous_topic`).
  Mustaqil topshiriq yakunlash shartiga kirmaydi, lekin yopiq mavzuning mustaqili ham yopiq.

Shart bo'lmagan bosqich bajarilgan hisoblanadi: qadamsiz yoki ma'ruzasiz mavzu, topshiriqsiz mavzu,
faol savolsiz test. "Topshirilgan" laboratoriya — tekshiruvi tugagan (`done`) har qanday urinish
(mashq va tushunish savoli kutilayotgani ham): talaba ishni bajargan, rasmiy ball esa bahoga alohida
ta'sir qiladi. Test — topshirilgan (yakunlangan) har qanday urinish, ballidan qat'i nazar.

Qulf kirish oynalari (ACC-02..03) ustidan qo'shimcha shart: oyna tekshiruvi o'z joyida qoladi.
Faqat talabaga qo'llanadi — o'qituvchining ko'rib chiqish rejimi (AGR-10) boshqa endpoint'larda.
Hisob 6 ta so'rov, mavzular soniga bog'liq emas; sozlama o'chiq bo'lsa — 0 ta so'rov.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from django.db.models import Count
from rest_framework.exceptions import PermissionDenied

from apps.accounts.models import User
from apps.courses.models import LectureProgress, Question, QuizAttempt, Topic
from apps.grading.models import Assignment, Submission, SubmissionStatus, WorkKind
from apps.sections.models import Section

LOCKED_CODE = "sequence_locked"


class Stage(StrEnum):
    """Endpoint qaysi bosqichga tegishli: mavzu (ma'ruza, mustaqil), laboratoriya yoki test."""

    TOPIC = "topic"
    LAB = "lab"
    QUIZ = "quiz"


class Reason(StrEnum):
    PREVIOUS_TOPIC = "previous_topic"
    LECTURE = "lecture"
    LAB = "lab"


MESSAGES = {
    Reason.PREVIOUS_TOPIC: "Avval «{title}» mavzusini yakunlang: ma'ruza, laboratoriya va test.",
    Reason.LECTURE: "Avval shu mavzu ma'ruzasini oxirigacha ko'ring.",
    Reason.LAB: "Avval shu mavzu laboratoriyasini topshiring.",
}


@dataclass(frozen=True)
class TopicFacts:
    """Bitta mavzu bo'yicha talaba holati (sof ma'lumot — qulf hisobi DB'siz test qilinadi)."""

    topic_id: int
    code: str
    title: str
    needs_lecture: bool
    lecture_done: bool
    needs_lab: bool
    lab_done: bool
    needs_quiz: bool
    quiz_done: bool

    @property
    def completed(self) -> bool:
        return (
            (self.lecture_done or not self.needs_lecture)
            and (self.lab_done or not self.needs_lab)
            and (self.quiz_done or not self.needs_quiz)
        )


@dataclass(frozen=True)
class Lock:
    reason: Reason
    # `previous_topic` da — yakunlanmagan birinchi oldingi mavzu.
    blocking_code: str | None = None
    blocking_title: str | None = None

    @property
    def message(self) -> str:
        return MESSAGES[self.reason].format(title=self.blocking_title or "")


@dataclass(frozen=True)
class TopicLocks:
    topic: Lock | None
    lab: Lock | None
    quiz: Lock | None

    def for_stage(self, stage: Stage) -> Lock | None:
        return {Stage.TOPIC: self.topic, Stage.LAB: self.lab, Stage.QUIZ: self.quiz}[stage]


OPEN = TopicLocks(topic=None, lab=None, quiz=None)


def compute_locks(facts: Iterable[TopicFacts]) -> dict[int, TopicLocks]:
    """Mavzular kurs tartibida; natija — `topic_id` → qulflar. Qulf tranzitiv: birinchi
    yakunlanmagan mavzudan keyingi hamma mavzu yopiq (sabab — o'sha birinchi mavzu)."""
    result: dict[int, TopicLocks] = {}
    blocker: TopicFacts | None = None
    for item in facts:
        topic_lock = (
            Lock(Reason.PREVIOUS_TOPIC, blocker.code, blocker.title)
            if blocker is not None
            else None
        )
        lecture_lock = (
            Lock(Reason.LECTURE) if item.needs_lecture and not item.lecture_done else None
        )
        lab_lock = Lock(Reason.LAB) if item.needs_lab and not item.lab_done else None
        result[item.topic_id] = TopicLocks(
            topic=topic_lock,
            lab=topic_lock or lecture_lock,
            quiz=topic_lock or lecture_lock or lab_lock,
        )
        if blocker is None and not item.completed:
            blocker = item
    return result


def course_facts(student: User, section: Section) -> list[TopicFacts]:
    """Kurs mavzulari tartibida talaba holati — 6 ta so'rov (mavzular soniga bog'liq emas)."""
    course_id = section.course_id
    topics = list(
        Topic.objects.filter(course_id=course_id)
        .annotate(step_total=Count("lecture__steps"))
        .order_by("order")
        .values_list("pk", "code", "title", "step_total")
    )
    lecture_done = {
        topic_id
        for topic_id, max_step, total in LectureProgress.objects.filter(
            student=student, topic__course_id=course_id
        )
        .annotate(total=Count("topic__lecture__steps"))
        .values_list("topic_id", "max_step", "total")
        if total and max_step >= total
    }
    lab_topics = set(
        Assignment.objects.filter(course_id=course_id).values_list("topic_code", flat=True)
    )
    lab_done = set(
        Submission.objects.filter(
            student_assignment__student=student,
            student_assignment__assignment__course_id=course_id,
            kind=WorkKind.LAB,
            status=SubmissionStatus.DONE,
        ).values_list("student_assignment__assignment__topic_code", flat=True)
    )
    quiz_topics = set(
        Question.objects.filter(topic__course_id=course_id, is_active=True).values_list(
            "topic_id", flat=True
        )
    )
    quiz_done = set(
        QuizAttempt.objects.filter(
            student=student,
            topic__course_id=course_id,
            submitted_at__isnull=False,
            preview=False,
        ).values_list("topic_id", flat=True)
    )
    return [
        TopicFacts(
            topic_id=pk,
            code=code,
            title=title,
            needs_lecture=bool(step_total),
            lecture_done=pk in lecture_done,
            needs_lab=code in lab_topics,
            lab_done=code in lab_done,
            needs_quiz=pk in quiz_topics,
            quiz_done=pk in quiz_done,
        )
        for pk, code, title, step_total in topics
    ]


def section_locks(student: User, section: Section) -> dict[int, TopicLocks]:
    """`topic_id` → qulflar; sozlama o'chiq — bo'sh lug'at (hamma ochiq, so'rovsiz)."""
    if not section.strict_sequence:
        return {}
    return compute_locks(course_facts(student, section))


class SequenceLocked(PermissionDenied):
    """403 `{"code": "sequence_locked", "reason": ..., "detail": ..., "topic"?: ...}`."""

    default_code = LOCKED_CODE

    def __init__(self, lock: Lock) -> None:
        body: dict[str, str] = {
            "code": LOCKED_CODE,
            "reason": lock.reason.value,
            "detail": lock.message,
        }
        if lock.blocking_code is not None:
            body["topic"] = lock.blocking_code
        super().__init__(body)


def ensure_unlocked(student: User, section: Section, topic: Topic, stage: Stage) -> None:
    """Talaba endpoint'i uchun: bosqich yopiq bo'lsa — 403 `sequence_locked`."""
    lock = section_locks(student, section).get(topic.pk, OPEN).for_stage(stage)
    if lock is not None:
        raise SequenceLocked(lock)
