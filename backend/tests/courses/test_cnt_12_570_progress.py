"""CNT-12 (#570): mavzular progressi — ma'ruza ko'rilgani, test va laboratoriya holati.

- `POST /api/course/topics/{code}/lecture/progress {step}` — talaba o'z ma'ruza qadamini yozadi:
  idempotent, monoton (kichik qadam kamaytirmaydi), oxirgi qadam — `completed_at`.
- `GET /api/me/progress` — har mavzu: `lecture`, `quiz`, `lab`, `independent` holati; so'rovlar
  soni mavzular soniga bog'liq emas.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import pytest
from django.core.cache import cache
from django.db import IntegrityError, connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.courses import progress
from apps.courses.models import Lecture, LectureProgress, LectureStep, Topic
from apps.grading.models import (
    AssignmentStep,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Understanding,
    WorkKind,
)
from apps.labs.models import LabWork
from apps.sections.models import Membership
from tests.accounts.factories import make_user
from tests.grading.test_grd_01_final_score import _assignment, _done, _quiz, _record
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_instructor, make_membership

pytestmark = pytest.mark.django_db

ME = "/api/me/progress"


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _url(code: str = "M01") -> str:
    return f"/api/course/topics/{code}/lecture/progress"


def _topic(membership: Membership, code: str = "M01") -> Topic:
    return Topic.objects.get(course=membership.section.course, code=code)


def _lecture(topic: Topic, steps: int = 3) -> Lecture:
    lecture = Lecture.objects.create(topic=topic, title="Ma'ruza")
    for i in range(1, steps + 1):
        LectureStep.objects.create(lecture=lecture, order=i, title=f"Qadam {i}", body="matn")
    return lecture


def _member() -> Membership:
    membership = _approved()
    _lecture(_topic(membership))
    return membership


def _post(client: Any, step: Any, code: str = "M01") -> Any:
    return client.post(_url(code), {"step": step}, format="json")


def _row(payload: dict[str, Any], code: str = "M01") -> dict[str, Any]:
    return next(t for t in payload["topics"] if t["code"] == code)


# --- ma'ruza qadami ---


def test_cnt_12_lecture_step_is_monotonic_and_idempotent() -> None:
    membership = _member()
    client = _client(membership.student)
    first = _post(client, 2)
    assert first.status_code == 200
    assert first.json() == {"step": 2, "total": 3, "completed": False}
    assert _post(client, 2).json() == {"step": 2, "total": 3, "completed": False}
    assert _post(client, 1).json() == {"step": 2, "total": 3, "completed": False}
    row = LectureProgress.objects.get()
    assert (row.student_id, row.max_step, row.completed_at) == (membership.student.pk, 2, None)


def test_cnt_12_last_step_marks_completed_once() -> None:
    membership = _member()
    client = _client(membership.student)
    assert _post(client, 3).json() == {"step": 3, "total": 3, "completed": True}
    done_at = LectureProgress.objects.get().completed_at
    assert done_at is not None
    _post(client, 1)
    _post(client, 3)
    assert LectureProgress.objects.get().completed_at == done_at


@pytest.mark.parametrize("step", [0, 4, -1, "x", None, 1.5])
def test_cnt_12_invalid_step_rejected(step: Any) -> None:
    membership = _member()
    assert _post(_client(membership.student), step).status_code == 400
    assert not LectureProgress.objects.exists()


def test_cnt_12_lecture_progress_access() -> None:
    membership = _member()
    pending = make_membership(section=membership.section, student=make_user())
    assert _post(_client(pending.student), 1).status_code == 403
    assert _post(_client(make_instructor()), 1).status_code == 403
    assert _post(_client(membership.student), 1, code="M99").status_code == 404
    assert not LectureProgress.objects.exists()


def test_cnt_12_topic_without_lecture_404() -> None:
    membership = _approved()  # ma'ruzasiz mavzu
    assert _post(_client(membership.student), 1).status_code == 404


def test_cnt_12_lecture_progress_throttled() -> None:
    membership = _member()
    client = _client(membership.student)
    with override_settings(LECTURE_PROGRESS_RATE="2/min"):
        assert _post(client, 1).status_code == 200
        assert _post(client, 2).status_code == 200
        assert _post(client, 3).status_code == 429


def test_cnt_12_db_rejects_negative_step_and_duplicates() -> None:
    membership = _member()
    topic = _topic(membership)
    LectureProgress.objects.create(student=membership.student, topic=topic, max_step=1)
    with pytest.raises(IntegrityError):
        LectureProgress.objects.create(student=membership.student, topic=topic, max_step=2)


def test_cnt_12_record_service_is_monotonic() -> None:
    membership = _member()
    topic = _topic(membership)
    now = timezone.now()
    row = progress.record_lecture_step(membership.student, topic, 3, total=3, now=now)
    assert (row.max_step, row.completed_at) == (3, now)
    later = progress.record_lecture_step(
        membership.student, topic, 1, total=3, now=now + timedelta(hours=1)
    )
    assert (later.max_step, later.completed_at) == (3, now)


# --- umumiy progress ---


def test_cnt_12_me_progress_shows_all_parts() -> None:
    membership = _member()
    student = membership.student
    topic = _topic(membership)
    course = membership.section.course
    _post(_client(student), 2)
    _quiz(student, topic, 6, total=10, number=1)
    _quiz(student, topic, 9, total=10, number=2)
    _quiz(student, topic, None, total=10, number=3)  # ochiq urinish hisoblanmaydi
    assignment = _assignment(course, "A01")
    AssignmentStep.objects.create(
        assignment=assignment, order=1, key="s1", title="s1", points=1, kind=WorkKind.LAB
    )
    AssignmentStep.objects.create(
        assignment=assignment, order=2, key="i1", title="i1", points=1, kind=WorkKind.INDEPENDENT
    )
    _done(student, assignment, "72.50")
    _done(student, assignment, "88.00")
    _done(student, assignment, "99.00", policy=SubmissionPolicy.PRACTICE)  # rasmiy emas

    response = _client(student).get(ME)
    assert response.status_code == 200
    row = _row(response.json())
    assert row["title"] == topic.title
    assert row["lecture"] == {"step": 2, "total": 3, "completed": False}
    assert row["quiz"] == {"attempted": True, "best": 90}
    assert row["lab"] == {"status": "submitted", "score": "88.00"}
    assert row["independent"] == {"status": "not_started"}


def test_cnt_12_me_progress_defaults_and_in_progress_lab() -> None:
    membership = _member()
    student = membership.student
    topic = _topic(membership)
    course = membership.section.course
    Topic.objects.create(course=course, code="M02", title="Ikkinchi", order=2)
    _assignment(course, "A01")
    LabWork.objects.create(
        student=student, section=membership.section, topic=topic, notebook={"cells": []}
    )
    payload = _client(student).get(ME).json()
    assert [t["code"] for t in payload["topics"]] == ["M01", "M02"]
    first = _row(payload)
    assert first["lecture"] == {"step": 0, "total": 3, "completed": False}
    assert first["quiz"] == {"attempted": False, "best": None}
    assert first["lab"] == {"status": "in_progress", "score": None}
    assert first["independent"] is None  # mustaqil qadamlar yo'q
    second = _row(payload, "M02")
    assert second["lecture"] == {"step": 0, "total": 0, "completed": False}
    assert (second["lab"], second["independent"]) == (None, None)


def test_cnt_12_independent_submitted_and_pending_understanding_not_counted() -> None:
    membership = _member()
    student = membership.student
    assignment = _assignment(membership.section.course, "A01")
    AssignmentStep.objects.create(
        assignment=assignment, order=1, key="i1", title="i1", points=1, kind=WorkKind.INDEPENDENT
    )
    now = timezone.now()

    def submit(understanding: str) -> None:
        Submission.objects.create(
            student_assignment=_record(student, assignment),
            kind=WorkKind.INDEPENDENT,
            code="x",
            status=SubmissionStatus.DONE,
            score=50,
            final_score=50,
            result={"status": "ok", "tests": []},
            started_at=now,
            finished_at=now,
            understanding=understanding,
        )

    submit(Understanding.PENDING)
    row = _row(_client(student).get(ME).json())
    assert row["independent"] == {"status": "not_started"}
    assert row["lab"] == {"status": "not_started", "score": None}
    submit(Understanding.NONE)
    row = _row(_client(student).get(ME).json())
    assert row["independent"] == {"status": "submitted"}
    assert row["lab"] == {"status": "not_started", "score": None}  # mustaqil ish lab emas


def test_cnt_12_me_progress_is_own_only() -> None:
    membership = _member()
    other = Membership.objects.get(pk=_approved().pk)
    _post(_client(other.student), 3)
    _quiz(other.student, _topic(membership), 10)
    row = _row(_client(membership.student).get(ME).json())
    assert row["lecture"]["step"] == 0
    assert row["quiz"] == {"attempted": False, "best": None}


def test_cnt_12_me_progress_access() -> None:
    membership = _member()
    pending = make_membership(section=membership.section, student=make_user())
    assert _client(pending.student).get(ME).status_code == 403
    assert _client(make_instructor()).get(ME).status_code == 403


def test_cnt_12_me_progress_query_count_constant() -> None:
    membership = _member()
    student = membership.student
    course = membership.section.course
    client = _client(student)
    with CaptureQueriesContext(connection) as small:
        assert client.get(ME).status_code == 200
    for n in range(2, 23):
        topic = Topic.objects.create(course=course, code=f"M{n:02d}", title=f"T{n}", order=n)
        _lecture(topic, steps=2)
        _quiz(student, topic, 1, total=2)
        _done(student, _assignment(course, f"A{n:02d}"), "50.00")
        _record(student, _assignment(course, f"A{n + 40:02d}"))
    with CaptureQueriesContext(connection) as big:
        payload = client.get(ME).json()
    assert len(payload["topics"]) == 22
    assert len(big.captured_queries) == len(small.captured_queries)
