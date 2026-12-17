"""ACC-13 (#571): qat'iy ketma-ketlik — ma'ruza → laboratoriya → test → keyingi mavzu.

Qulf faqat UI'da emas: har talaba endpoint'i (laboratoriya, test, ma'ruza, mustaqil)
to'g'ridan-to'g'ri chaqirilganda ham 403 `sequence_locked` + sabab. Sozlama o'chiq (default) —
xatti-harakat o'zgarmaydi. Kirish oynalari (ACC-02..03) o'z joyida; o'qituvchining ko'rib
chiqish rejimiga (AGR-10) qulf yo'q.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.audit.models import Action, AuditLog
from apps.courses.models import Lecture, LectureProgress, LectureStep, Question, QuizAttempt, Topic
from apps.grading.content import import_labs
from apps.grading.models import (
    Assignment,
    StudentAssignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Understanding,
)
from apps.grading.sandbox import fake
from apps.sections.models import AccessWindow, Membership, Section, WindowMode
from apps.sections.sequence import Reason, Stage, TopicFacts, compute_locks
from tests.accounts.factories import make_user
from tests.grading.test_agr_07_assignment_import import content  # noqa: F401  (fixture)
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_instructor

pytestmark = pytest.mark.django_db

LOCKED = "sequence_locked"
PROGRESS = "/api/me/progress"


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.responses.clear()
    fake.calls.clear()
    yield
    cache.clear()


def _lecture(topic: Topic, steps: int = 2) -> None:
    lecture = Lecture.objects.create(topic=topic, title=f"Ma'ruza {topic.code}")
    for i in range(1, steps + 1):
        LectureStep.objects.create(lecture=lecture, order=i, title=f"Qadam {i}", body="matn")


def _question(topic: Topic) -> None:
    Question.objects.create(
        topic=topic,
        key=f"{topic.order:064x}",
        text="Savol?",
        options=["a", "b"],
        answer=0,
        position=1,
    )


def _course(content: Path, *, strict: bool = True) -> Membership:  # noqa: F811
    """M01 va M02: ma'ruza (2 qadam), laboratoriya (har biriga topshiriq) va test, oynalar ochiq."""
    membership = _approved(strict_sequence=strict)
    section = membership.section
    m1 = Topic.objects.get(course=section.course, code="M01")
    m1.title = "Birinchi"
    m1.save(update_fields=["title"])
    m2 = Topic.objects.create(course=section.course, code="M02", title="Ikkinchi", order=2)
    AccessWindow.objects.create(
        section=section,
        topic=m2,
        mode=WindowMode.OPEN_NOW,
        opens_at=timezone.now() - timedelta(minutes=1),
    )
    import_labs(content, section.course)
    first = Assignment.objects.get()
    Assignment.objects.update(topic_code="M01")
    second = Assignment.objects.get(pk=first.pk)
    second.pk = None
    second.code = "A02"
    second.topic_code = "M02"
    second.save()
    for variant in first.variants.all():
        variant.pk = None
        variant.assignment = second
        variant.save()
    for topic in (m1, m2):
        _lecture(topic)
        _question(topic)
    return membership


@pytest.fixture
def strict(content: Path) -> Membership:  # noqa: F811
    return _course(content)


def _topic(membership: Membership, code: str) -> Topic:
    return Topic.objects.get(course=membership.section.course, code=code)


def _finish_lecture(membership: Membership, code: str = "M01") -> None:
    LectureProgress.objects.create(
        student=membership.student,
        topic=_topic(membership, code),
        max_step=2,
        completed_at=timezone.now(),
    )


def _lab_done(
    membership: Membership,
    code: str = "M01",
    *,
    status: str = SubmissionStatus.DONE,
    policy: str = SubmissionPolicy.ON_TIME,
    understanding: str = Understanding.NONE,
) -> None:
    assignment = Assignment.objects.get(course=membership.section.course, topic_code=code)
    record, _ = StudentAssignment.objects.get_or_create(
        student=membership.student,
        assignment=assignment,
        defaults={"variant": assignment.variants.first(), "level": "basic", "seed": 1},
    )
    now = timezone.now()
    done = status == SubmissionStatus.DONE
    Submission.objects.create(
        student_assignment=record,
        code="x",
        status=status,
        score=1 if done else None,
        final_score=1 if done else None,
        result={"status": "ok", "tests": []} if done else {},
        started_at=now,
        finished_at=now if done else None,
        policy=policy,
        understanding=understanding,
    )


def _quiz_done(membership: Membership, code: str = "M01", *, submitted: bool = True) -> None:
    now = timezone.now()
    QuizAttempt.objects.create(
        student=membership.student,
        topic=_topic(membership, code),
        number=1,
        deadline=now + timedelta(minutes=15),
        submitted_at=now if submitted else None,
        score=0 if submitted else None,
        max_score=1,
    )


def _complete(membership: Membership, code: str = "M01") -> None:
    _finish_lecture(membership, code)
    _lab_done(membership, code)
    _quiz_done(membership, code)


def _lab_endpoints(code: str) -> list[tuple[str, str]]:
    base = f"/api/labs/{code}"
    return [
        ("get", f"{base}/assignment"),
        ("get", f"{base}/submissions"),
        ("post", f"{base}/submissions"),
        ("get", f"{base}/work"),
        ("put", f"{base}/work"),
        ("post", f"{base}/events"),
        ("post", f"{base}/activity"),
        ("get", f"{base}/help"),
        ("post", f"{base}/help"),
        ("delete", f"{base}/help"),
        ("get", f"{base}/messages"),
        ("get", f"{base}/tutor/status"),
        ("post", f"{base}/tutor"),
        ("get", f"{base}/comments"),
        ("post", f"{base}/comments"),
    ]


def _quiz_endpoints(code: str) -> list[tuple[str, str]]:
    return [
        ("get", f"/api/course/topics/{code}/quiz"),
        ("post", f"/api/course/topics/{code}/quiz/attempts"),
    ]


def _topic_endpoints(code: str) -> list[tuple[str, str]]:
    return [
        ("get", f"/api/course/topics/{code}/lecture"),
        ("post", f"/api/course/topics/{code}/lecture/progress"),
        ("get", f"/api/labs/{code}/independent"),
        ("post", f"/api/labs/{code}/independent/submissions"),
    ]


ALL_M02 = _topic_endpoints("M02") + _lab_endpoints("M02") + _quiz_endpoints("M02")


def _call(client: Any, method: str, url: str) -> Any:
    return getattr(client, method)(url, {}, format="json")


def _lock(response: Any) -> dict[str, Any] | None:
    if response.status_code != 403:
        return None
    body = response.json()
    return body if body.get("code") == LOCKED else None


# --- Sof qulf hisobi -------------------------------------------------------------------------


def _facts(code: str, **flags: bool) -> TopicFacts:
    base = {
        "needs_lecture": True,
        "lecture_done": True,
        "needs_lab": True,
        "lab_done": True,
        "needs_quiz": True,
        "quiz_done": True,
    }
    base.update(flags)
    return TopicFacts(topic_id=int(code[1:]), code=code, title=f"T{code}", **base)


def test_acc_13_compute_locks_chain_and_transitive() -> None:
    locks = compute_locks(
        [
            _facts("M1"),
            _facts("M2", lecture_done=False, lab_done=False, quiz_done=False),
            _facts("M3"),  # bajarilgan bo'lsa ham — oldingisi yakunlanmagan
        ]
    )
    assert locks[1].topic is locks[1].lab is locks[1].quiz is None
    assert locks[2].topic is None
    assert locks[2].lab is not None
    assert locks[2].lab.reason == Reason.LECTURE
    assert locks[2].quiz is not None
    assert locks[2].quiz.reason == Reason.LECTURE
    for stage in Stage:
        lock = locks[3].for_stage(stage)
        assert lock is not None
        assert (lock.reason, lock.blocking_code) == (Reason.PREVIOUS_TOPIC, "M2")
        assert "TM2" in lock.message


def test_acc_13_compute_locks_quiz_waits_for_lab_and_optional_stages() -> None:
    locks = compute_locks(
        [
            _facts("M1", lab_done=False, quiz_done=False),
            # Laboratoriyasiz: ma'ruza → test; ma'ruzasiz va testsiz mavzu — yakunlangan.
            _facts("M2", needs_lab=False, lab_done=False, lecture_done=False, quiz_done=False),
        ]
    )
    assert locks[1].lab is None
    assert locks[1].quiz is not None
    assert locks[1].quiz.reason == Reason.LAB
    assert locks[2].topic is not None  # M1 yakunlanmagan
    locks = compute_locks(
        [
            _facts("M1", needs_lab=False, lab_done=False, quiz_done=False),
            _facts(
                "M2", needs_lecture=False, lecture_done=False, needs_quiz=False, quiz_done=False
            ),
            _facts("M3", lecture_done=False),
        ]
    )
    assert locks[1].quiz is None  # ma'ruza ko'rilgan, laboratoriya yo'q
    assert locks[2].topic is not None
    assert locks[2].topic.blocking_code == "M1"
    locks = compute_locks(
        [
            _facts("M1"),
            _facts(
                "M2", needs_lecture=False, lecture_done=False, needs_quiz=False, quiz_done=False
            ),
            _facts("M3", lecture_done=False),
        ]
    )
    assert locks[3].topic is None  # M2 da faqat laboratoriya — topshirilgan
    assert locks[3].lab is not None
    assert locks[3].lab.reason == Reason.LECTURE


# --- Sozlama o'chiq — xatti-harakat o'zgarmaydi ----------------------------------------------


@pytest.mark.parametrize(
    ("method", "url"),
    _topic_endpoints("M01") + _lab_endpoints("M01") + _quiz_endpoints("M01") + ALL_M02,
)
def test_acc_13_off_by_default_nothing_locked(
    content: Path,  # noqa: F811
    method: str,
    url: str,
) -> None:
    membership = _course(content, strict=False)
    assert Section._meta.get_field("strict_sequence").default is False
    assert _lock(_call(_client(membership.student), method, url)) is None


# --- Har endpoint'da qulf --------------------------------------------------------------------


@pytest.mark.parametrize(("method", "url"), _lab_endpoints("M01"))
def test_acc_13_lab_locked_until_lecture_finished(
    strict: Membership, method: str, url: str
) -> None:
    client = _client(strict.student)
    body = _lock(_call(client, method, url))
    assert body is not None
    assert body["reason"] == "lecture"
    assert body["detail"]
    assert "topic" not in body
    _finish_lecture(strict)
    assert _lock(_call(client, method, url)) is None


@pytest.mark.parametrize(("method", "url"), _quiz_endpoints("M01"))
def test_acc_13_quiz_locked_until_lab_submitted(strict: Membership, method: str, url: str) -> None:
    client = _client(strict.student)
    assert (_lock(_call(client, method, url)) or {}).get("reason") == "lecture"
    _finish_lecture(strict)
    assert (_lock(_call(client, method, url)) or {}).get("reason") == "lab"
    _lab_done(strict, status=SubmissionStatus.QUEUED)  # hali tekshirilmagan — topshirilmagan
    assert (_lock(_call(client, method, url)) or {}).get("reason") == "lab"
    _lab_done(strict)
    assert _lock(_call(client, method, url)) is None


def test_acc_13_quiz_start_succeeds_after_lab(strict: Membership) -> None:
    client = _client(strict.student)
    _finish_lecture(strict)
    _lab_done(strict)
    response = client.post("/api/course/topics/M01/quiz/attempts")
    assert response.status_code == 201


@pytest.mark.parametrize(
    "kwargs",
    [
        {"policy": SubmissionPolicy.PRACTICE},
        {"understanding": Understanding.PENDING},
        {"policy": SubmissionPolicy.LATE},
    ],
)
def test_acc_13_any_finished_lab_submission_counts(
    strict: Membership, kwargs: dict[str, str]
) -> None:
    _finish_lecture(strict)
    _lab_done(strict, **kwargs)
    assert _lock(_client(strict.student).get("/api/course/topics/M01/quiz")) is None


def test_acc_13_topic_without_lab_lecture_then_quiz(strict: Membership) -> None:
    Assignment.objects.filter(topic_code="M01").delete()
    client = _client(strict.student)
    assert (_lock(client.get("/api/course/topics/M01/quiz")) or {}).get("reason") == "lecture"
    _finish_lecture(strict)
    assert _lock(client.get("/api/course/topics/M01/quiz")) is None
    _quiz_done(strict)
    # M01 yakunlandi (laboratoriya shart emas) — M02 ma'ruzasi ochiq.
    assert _lock(client.get("/api/course/topics/M02/lecture")) is None


@pytest.mark.parametrize(("method", "url"), ALL_M02)
def test_acc_13_next_topic_locked_until_previous_completed(
    strict: Membership, method: str, url: str
) -> None:
    client = _client(strict.student)
    _finish_lecture(strict)
    _lab_done(strict)
    _quiz_done(strict, submitted=False)  # ochiq urinish — test yakunlanmagan
    body = _lock(_call(client, method, url))
    assert body is not None
    assert (body["reason"], body["topic"]) == ("previous_topic", "M01")
    assert "Birinchi" in body["detail"]  # mavzu nomi bilan


@pytest.mark.parametrize(("method", "url"), _topic_endpoints("M02"))
def test_acc_13_next_topic_opens_after_lecture_lab_quiz(
    strict: Membership, method: str, url: str
) -> None:
    _complete(strict)
    assert _lock(_call(_client(strict.student), method, url)) is None


def test_acc_13_next_topic_lab_then_needs_its_own_lecture(strict: Membership) -> None:
    _complete(strict)
    client = _client(strict.student)
    assert (_lock(client.get("/api/labs/M02/work")) or {}).get("reason") == "lecture"
    _finish_lecture(strict, "M02")
    assert client.get("/api/labs/M02/work").status_code == 200


def test_acc_13_open_quiz_attempt_locked_when_setting_enabled_later(content: Path) -> None:  # noqa: F811
    membership = _course(content, strict=False)
    client = _client(membership.student)
    attempt = client.post("/api/course/topics/M01/quiz/attempts").json()["id"]
    Section.objects.filter(pk=membership.section_id).update(strict_sequence=True)
    answers = client.patch(
        f"/api/course/quiz/attempts/{attempt}/answers", {"answers": {}}, format="json"
    )
    assert (_lock(answers) or {}).get("reason") == "lecture"
    submit = client.post(
        f"/api/course/quiz/attempts/{attempt}/submit", {"answers": {}}, format="json"
    )
    assert (_lock(submit) or {}).get("reason") == "lecture"
    assert client.get(f"/api/course/quiz/attempts/{attempt}").status_code == 200  # o'qish ochiq
    assert QuizAttempt.objects.get(pk=attempt).submitted_at is None


# --- Kirish oynalari va ko'rib chiqish rejimi ------------------------------------------------


def test_acc_13_access_window_still_applies_when_unlocked(strict: Membership) -> None:
    _finish_lecture(strict)
    AccessWindow.objects.filter(topic__code="M01").delete()  # oyna yo'q — laboratoriya yopiq
    response = _client(strict.student).get("/api/labs/M01/assignment")
    assert response.status_code == 403
    assert response.json()["code"] == "lab_closed"


def test_acc_13_instructor_preview_and_lecture_not_locked(strict: Membership) -> None:
    instructor = strict.section.instructor
    client = _client(instructor)
    base = f"/api/sections/{strict.section_id}/preview"
    assert client.get(f"{base}/labs/M02/assignment").status_code == 200
    assert client.get(f"{base}/topics/M02/quiz").status_code == 200
    assert client.post(f"{base}/topics/M02/quiz/attempts").status_code == 201
    assert client.get("/api/course/topics/M02/lecture").status_code == 200


def test_acc_13_locks_are_per_student(strict: Membership) -> None:
    _complete(strict)
    peer = Membership.objects.get(pk=strict.pk)
    peer.pk = None
    peer.student = make_user()
    peer.save()
    assert _lock(_client(strict.student).get("/api/course/topics/M02/lecture")) is None
    body = _lock(_client(peer.student).get("/api/course/topics/M02/lecture"))
    assert body is not None
    assert body["reason"] == "previous_topic"


# --- GET /api/me/progress --------------------------------------------------------------------


def _rows(membership: Membership) -> dict[str, dict[str, Any]]:
    response = _client(membership.student).get(PROGRESS)
    assert response.status_code == 200
    return {row["code"]: row for row in response.json()["topics"]}


def test_acc_13_progress_reports_locks(strict: Membership) -> None:
    rows = _rows(strict)
    assert rows["M01"]["locked"] is False
    assert rows["M01"]["lock_reason"] is None
    assert rows["M01"]["locks"]["topic"] is None
    assert rows["M01"]["locks"]["lab"]["reason"] == "lecture"
    assert rows["M01"]["locks"]["quiz"]["reason"] == "lecture"
    assert rows["M02"]["locked"] is True
    assert "Birinchi" in rows["M02"]["lock_reason"]
    assert rows["M02"]["locks"]["topic"] == {
        "reason": "previous_topic",
        "topic": "M01",
        "detail": rows["M02"]["lock_reason"],
    }
    _complete(strict)
    rows = _rows(strict)
    assert rows["M01"]["locks"] == {"topic": None, "lab": None, "quiz": None}
    assert rows["M02"]["locked"] is False
    assert rows["M02"]["locks"]["lab"]["reason"] == "lecture"


def test_acc_13_progress_without_strict_has_no_locks(content: Path) -> None:  # noqa: F811
    rows = _rows(_course(content, strict=False))
    for row in rows.values():
        assert row["locked"] is False
        assert row["lock_reason"] is None
        assert row["locks"] == {"topic": None, "lab": None, "quiz": None}


def test_acc_13_progress_queries_do_not_grow_with_topics(strict: Membership) -> None:
    client = _client(strict.student)
    client.get(PROGRESS)
    with CaptureQueriesContext(connection) as few:
        client.get(PROGRESS)
    course = strict.section.course
    for order in range(3, 8):
        topic = Topic.objects.create(course=course, code=f"M{order:02d}", title="T", order=order)
        _lecture(topic)
        _question(topic)
    with CaptureQueriesContext(connection) as many:
        client.get(PROGRESS)
    assert len(many) == len(few)


def test_acc_13_lab_endpoint_query_cost_when_off(content: Path) -> None:  # noqa: F811
    """Sozlama o'chiq — qulf hisobi uchun so'rov yo'q (faqat bitta bayroq o'qiladi)."""
    off = _course(content, strict=False)
    client = _client(off.student)
    client.get("/api/labs/M01/work")
    with CaptureQueriesContext(connection) as queries:
        client.get("/api/labs/M01/work")
    sql = " ".join(q["sql"] for q in queries.captured_queries)
    assert "courses_lectureprogress" not in sql
    assert "courses_quizattempt" not in sql


# --- Sozlamalar API (SET) va audit (ADM-02) --------------------------------------------------


def _settings_url(section: Section) -> str:
    return f"/api/sections/{section.pk}/settings"


def test_acc_13_settings_toggle_audited(strict: Membership) -> None:
    section = strict.section
    Section.objects.filter(pk=section.pk).update(strict_sequence=False)
    client = _client(section.instructor)
    assert client.get(_settings_url(section)).json()["effective"]["strict_sequence"] is False
    response = client.patch(_settings_url(section), {"strict_sequence": True}, format="json")
    assert response.status_code == 200
    assert response.json()["effective"]["strict_sequence"] is True
    section.refresh_from_db()
    assert section.strict_sequence is True
    entry = AuditLog.objects.get(action=Action.SECTION_SETTINGS_CHANGED)
    assert (entry.before, entry.after) == ({"strict_sequence": False}, {"strict_sequence": True})
    # O'zgarishsiz takror — yangi audit yozuvi yo'q.
    client.patch(_settings_url(section), {"strict_sequence": True}, format="json")
    assert AuditLog.objects.filter(action=Action.SECTION_SETTINGS_CHANGED).count() == 1


@pytest.mark.parametrize("value", [None, "x", 2])
def test_acc_13_settings_rejects_null_and_garbage(strict: Membership, value: Any) -> None:
    section = strict.section
    response = _client(section.instructor).patch(
        _settings_url(section), {"strict_sequence": value}, format="json"
    )
    assert response.status_code == 400
    section.refresh_from_db()
    assert section.strict_sequence is True


def test_acc_13_settings_idor_foreign_instructor_404_student_403(strict: Membership) -> None:
    section = strict.section
    payload = {"strict_sequence": False}
    foreign = _client(make_instructor()).patch(_settings_url(section), payload, format="json")
    assert foreign.status_code == 404
    student = _client(strict.student).patch(_settings_url(section), payload, format="json")
    assert student.status_code == 403
    section.refresh_from_db()
    assert section.strict_sequence is True
    assert not AuditLog.objects.filter(action=Action.SECTION_SETTINGS_CHANGED).exists()
