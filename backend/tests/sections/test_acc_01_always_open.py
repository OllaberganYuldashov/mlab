"""ACC-01 (#558): ma'ruza va mavzu testi a'zo talabaga oyna yo'q bo'lsa ham ochiq, lab esa yopiq.

Avval `windows.material_always_open` sof funksiyasi testlanardi, lekin ilova uni ishlatmasdi
(o'lik kod, #536 ARX-11) — endi xatti-harakat haqiqiy endpoint'lar orqali tekshiriladi. Mustaqil
ish (muddat belgilanmagan — doim o'z vaqtida) — `test_acc_policy.py` (`independent_policy`).
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from django.core.cache import cache

from apps.courses.models import Lecture, LectureStep, Question, Topic
from apps.sections.models import AccessWindow, Membership
from tests.labs.test_lab_05_autosave import _approved, _client

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def membership() -> Membership:
    membership = _approved(open_window=False)
    assert not AccessWindow.objects.exists()  # oyna yo'q = yopiq (ACC-02)
    topic = Topic.objects.get(course=membership.section.course, code="M01")
    lecture = Lecture.objects.create(topic=topic, title="Ma'ruza")
    LectureStep.objects.create(lecture=lecture, order=1, title="Kirish", body="Matn")
    for i in range(3):
        Question.objects.create(
            topic=topic,
            key=f"{i:064x}",
            text=f"Savol {i}",
            options=["a", "b"],
            answer=0,
            position=i + 1,
        )
    return membership


def test_acc_01_lecture_open_without_window(membership: Membership) -> None:
    response = _client(membership.student).get("/api/course/topics/M01/lecture")
    assert response.status_code == 200
    assert response.json()["steps"][0]["title"] == "Kirish"


def test_acc_01_quiz_open_without_window(membership: Membership) -> None:
    client = _client(membership.student)
    assert client.get("/api/course/topics/M01/quiz").status_code == 200
    assert client.post("/api/course/topics/M01/quiz/attempts").status_code == 201


def test_acc_01_lab_closed_without_window(membership: Membership) -> None:
    response = _client(membership.student).get("/api/labs/M01/work")
    assert response.status_code == 200
    assert response.json()["policy"] == "closed"
    topics = _client(membership.student).get("/api/course/topics").json()
    m01 = next(t for t in topics["topics"] if t["code"] == "M01")
    assert m01["lab"]["status"] == "closed"
