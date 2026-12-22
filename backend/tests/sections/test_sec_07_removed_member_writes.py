"""SEC-07 (#413): guruhdan chiqarilgan talaba yozish amallarini bajara olmaydi.

SRS SEC-07: "chiqaradi; natijalar saqlanadi" — o'z natijalarini o'qish qoladi, lekin ochiq test
urinishiga javob saqlash/topshirish va tushunish savollariga javob — 403. Laboratoriya hodisasi
(INT-01) oyna yopiq bo'lsa yozilmaydi (`lab_closed`).
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from django.core.cache import cache

from apps.courses.models import Course, QuizAttempt
from apps.grading.models import Submission, Understanding
from apps.grading.sandbox import fake
from apps.labs.models import LabEvent
from apps.sections.models import Membership, MembershipStatus
from tests.courses.test_cnt_06_quiz import START, _bank, _student
from tests.courses.test_cnt_06_quiz import _client as _quiz_client
from tests.grading.test_int_02_understanding import _answer, _correct, _graded
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_course

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.responses.clear()
    yield
    cache.clear()


@pytest.fixture
def membership(membership_with_questions: Membership) -> Membership:
    return membership_with_questions


def _remove(student_id: int) -> None:
    Membership.objects.filter(student_id=student_id).update(status=MembershipStatus.REMOVED)


@pytest.fixture
def course() -> Course:
    course = make_course()
    course.quiz_questions, course.quiz_minutes, course.quiz_attempts = 3, 10, 2
    course.save()
    _bank(course)
    return course


def test_sec_07_removed_student_cannot_save_or_submit_quiz(course: Course) -> None:
    student = _student(course)
    client = _quiz_client(student)
    attempt = client.post(START).json()
    _remove(student.pk)
    url = f"/api/course/quiz/attempts/{attempt['id']}"

    saved = client.patch(f"{url}/answers", {"answers": {"1": 0}}, format="json")
    submitted = client.post(f"{url}/submit", {"answers": {"1": 0}}, format="json")

    assert (saved.status_code, submitted.status_code) == (403, 403)
    stored = QuizAttempt.objects.get(pk=attempt["id"])
    assert stored.submitted_at is None
    assert not stored.items.filter(chosen__isnull=False).exists()
    # Natijalar saqlanadi: o'z urinishini o'qish mumkin.
    assert client.get(url).status_code == 200


def test_sec_07_approved_student_quiz_writes_still_work(course: Course) -> None:
    client = _quiz_client(_student(course))
    attempt = client.post(START).json()
    url = f"/api/course/quiz/attempts/{attempt['id']}"
    assert client.patch(f"{url}/answers", {"answers": {"1": 0}}, format="json").status_code == 200
    assert client.post(f"{url}/submit", {"answers": {}}, format="json").status_code == 200


def test_sec_07_removed_student_cannot_answer_understanding(membership: Membership) -> None:
    sid = _graded(membership)["id"]
    right = _correct(sid)
    _remove(membership.student_id)

    response = _answer(membership, sid, right)

    assert response.status_code == 403
    assert Submission.objects.get(pk=sid).understanding == Understanding.PENDING
    # O'z urinish natijasini ko'rish qoladi.
    assert _client(membership.student).get(f"/api/submissions/{sid}").status_code == 200


def test_sec_07_other_student_still_404_on_answers(membership: Membership) -> None:
    sid = _graded(membership)["id"]
    other = _approved()
    response = _client(other.student).post(
        f"/api/submissions/{sid}/answers", {"answers": [0, 0]}, format="json"
    )
    assert response.status_code == 404


def test_int_01_lab_event_rejected_when_window_closed() -> None:
    client = _client(_approved(open_window=False).student)
    response = client.post(
        "/api/labs/M01/events", {"kind": "paste", "size": 5, "cell": "c1"}, format="json"
    )
    assert response.status_code == 403
    assert response.json()["code"] == "lab_closed"
    assert not LabEvent.objects.exists()


def test_int_01_lab_event_removed_member_forbidden() -> None:
    member = _approved()
    _remove(member.student_id)
    response = _client(member.student).post(
        "/api/labs/M01/events", {"kind": "paste", "size": 5, "cell": "c1"}, format="json"
    )
    assert response.status_code == 403
    assert not LabEvent.objects.exists()
