"""AGR-05, CNT-06 (#409): urinish savollari yaratilgan paytda qotiriladi (snapshot).

Daraja almashsa (`set_level`) yoki kontent qayta import qilinsa ham, javob kutilayotgan urinish
o'sha savollarni ko'rsatadi va o'sha to'g'ri javob bo'yicha baholanadi (avval: indeks yangi
variantga qo'llanib `IndexError` — 500, yoki boshqa savol baholanardi).
"""

from __future__ import annotations

import importlib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from django.core.cache import cache

from apps.courses.models import Course, Question, QuizItem
from apps.grading import variants
from apps.grading.content import import_labs
from apps.grading.models import Submission, Understanding, Variant
from apps.grading.sandbox import fake
from apps.sections.models import Membership
from tests.courses.test_cnt_06_quiz import START, _bank, _student
from tests.courses.test_cnt_06_quiz import _client as _quiz_client
from tests.grading.test_int_02_understanding import _answer, _correct, _graded
from tests.labs.test_lab_05_autosave import _client
from tests.sections.factories import make_course

pytestmark = pytest.mark.django_db

OTHER = [
    {"text": "Boshqa savol A", "options": ["p", "q", "r", "s"], "answer": 3},
    {"text": "Boshqa savol B", "options": ["p", "q", "r", "s"], "answer": 2},
]


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.responses.clear()
    yield
    cache.clear()


@pytest.fixture
def membership(membership_with_questions: Membership) -> Membership:
    return membership_with_questions


def _detail(membership: Membership) -> Any:
    url = (
        f"/api/sections/{membership.section.pk}/labs/M01/students/"
        f"{membership.student.pk}/submissions"
    )
    body = _client(membership.section.instructor).get(url).json()
    return body["submissions"][0]["understanding_detail"]


def test_agr_05_set_level_keeps_pending_attempt_questions(membership: Membership) -> None:
    body = _graded(membership)
    sid, shown = body["id"], body["questions"]
    right = _correct(sid)
    record = Submission.objects.get(pk=sid).student_assignment
    # Yangi darajada savollar boshqa va bittasi kam — eski indeks bilan 500 yoki boshqa savol.
    Variant.objects.exclude(level=record.level).update(questions=OTHER[:1])
    new_level = "advanced" if record.level != "advanced" else "basic"
    variants.set_level(
        membership.student, record.assignment, new_level, membership.section.instructor
    )

    again = _client(membership.student).get(f"/api/submissions/{sid}")
    assert again.status_code == 200
    assert again.json()["questions"] == shown
    response = _answer(membership, sid, right)
    assert response.status_code == 200
    assert (response.json()["understanding"], response.json()["final_score"]) == (
        "passed",
        "100.00",
    )
    # O'qituvchi ham talabaga berilgan savollarni ko'radi (joriy variantnikini emas).
    detail = _detail(membership)
    assert [d["text"] for d in detail] == [q["text"] for q in shown]
    assert [d["answer"] for d in detail] == right


def test_agr_05_reimport_keeps_pending_attempt_questions(
    membership: Membership,
    content: Path,
) -> None:
    body = _graded(membership)
    sid, shown = body["id"], body["questions"]
    right = _correct(sid)
    # Kontent muallifi savollarni joyida qayta yozdi (matn, variantlar, to'g'ri javob).
    replacement = "questions:\n" + "".join(
        f'  - text: "{q["text"]}"\n    options: {q["options"]}\n    answer: {q["answer"]}\n'
        for q in OTHER
    )
    for file in (content / "labs/A01-pandas/variants").glob("*.yaml"):
        text = file.read_text(encoding="utf-8")
        file.write_text(text.split("questions:")[0] + replacement, encoding="utf-8")
    import_labs(content, membership.section.course)
    assert Submission.objects.get(pk=sid).student_assignment.variant.questions == OTHER

    assert _client(membership.student).get(f"/api/submissions/{sid}").json()["questions"] == shown
    response = _answer(membership, sid, right)
    assert response.json()["understanding"] == "passed"


def test_agr_05_snapshot_hides_answers_from_student(membership: Membership) -> None:
    sid = _graded(membership)["id"]
    submission = Submission.objects.get(pk=sid)
    assert submission.understanding == Understanding.PENDING
    assert submission.question_snapshot is not None
    assert len(submission.question_snapshot) == 2
    assert all(set(q) == {"text", "options", "answer"} for q in submission.question_snapshot)
    raw = _client(membership.student).get(f"/api/submissions/{sid}").content.decode()
    assert '"answer"' not in raw


def test_agr_05_legacy_attempt_without_snapshot_no_500(membership: Membership) -> None:
    """Snapshot'siz eski yozuv: indeks variant chegarasidan tashqarida bo'lsa ham 500 yo'q."""
    sid = _graded(membership)["id"]
    Submission.objects.filter(pk=sid).update(question_snapshot=None, questions=[0, 7])
    assert _client(membership.student).get(f"/api/submissions/{sid}").json()["questions"] is None
    response = _answer(membership, sid, [0, 0])
    assert (response.status_code, response.json()["code"]) == (409, "not_awaiting_answers")
    assert _detail(membership) is None


def test_agr_05_legacy_attempt_without_snapshot_uses_variant(membership: Membership) -> None:
    sid = _graded(membership)["id"]
    right = _correct(sid)
    Submission.objects.filter(pk=sid).update(question_snapshot=None)
    assert len(_client(membership.student).get(f"/api/submissions/{sid}").json()["questions"]) == 2
    assert _answer(membership, sid, right).json()["understanding"] == "passed"


# --- Mavzu testi (CNT-06): savol bankidagi o'zgarish ochiq urinishni buzmasin -------------------


@pytest.fixture
def course() -> Course:
    course = make_course()
    course.quiz_questions, course.quiz_minutes, course.quiz_attempts = 3, 10, 2
    course.save()
    _bank(course)
    return course


def test_cnt_06_reimport_changing_options_keeps_open_attempt(course: Course) -> None:
    client = _quiz_client(_student(course))
    attempt = client.post(START).json()
    # Import savol matnini saqlab variantlarni qisqartirdi va to'g'ri javobni o'zgartirdi.
    Question.objects.update(options=["yangi a", "yangi b"], answer=1)

    reopened = client.get(f"/api/course/quiz/attempts/{attempt['id']}")
    assert reopened.status_code == 200
    assert reopened.json()["questions"] == attempt["questions"]
    answers = {
        str(q["position"]): next(i for i, t in enumerate(q["options"]) if t.startswith("to'g'ri"))
        for q in attempt["questions"]
    }
    result = client.post(
        f"/api/course/quiz/attempts/{attempt['id']}/submit", {"answers": answers}, format="json"
    ).json()
    assert result["score"] == 3
    assert all(q["options"][q["answer"]].startswith("to'g'ri") for q in result["questions"])


def test_cnt_06_quiz_item_snapshot_written_on_start(course: Course) -> None:
    client = _quiz_client(_student(course))
    attempt = client.post(START).json()
    items = QuizItem.objects.filter(attempt_id=attempt["id"]).select_related("question")
    assert items.count() == 3
    for item in items:
        assert item.question_snapshot == {
            "text": item.question.text,
            "options": item.question.options,
            "answer": item.question.answer,
        }


def test_cnt_06_legacy_quiz_item_without_snapshot_uses_question(course: Course) -> None:
    client = _quiz_client(_student(course))
    attempt = client.post(START).json()
    QuizItem.objects.update(question_snapshot=None)
    reopened = client.get(f"/api/course/quiz/attempts/{attempt['id']}").json()
    assert reopened["questions"] == attempt["questions"]


# --- Backfill migratsiyalari (#409): eski yozuvlarga nusxa ---------------------------------------


def test_agr_05_backfill_fills_valid_and_skips_out_of_range(membership: Membership) -> None:
    from django.apps import apps

    backfill = importlib.import_module("apps.grading.migrations.0009_backfill_question_snapshot")
    good = _graded(membership)["id"]
    expected = Submission.objects.get(pk=good).question_snapshot
    Submission.objects.filter(pk=good).update(question_snapshot=None)
    _answer(membership, good, _correct(good))
    bad = _graded(membership)["id"]
    Submission.objects.filter(pk=bad).update(question_snapshot=None, questions=[0, 9])

    backfill.forwards(apps, None)

    assert Submission.objects.get(pk=good).question_snapshot == expected
    assert Submission.objects.get(pk=bad).question_snapshot is None


def test_cnt_06_backfill_quiz_items(course: Course) -> None:
    from django.apps import apps

    backfill = importlib.import_module("apps.courses.migrations.0011_backfill_question_snapshot")
    attempt = _quiz_client(_student(course)).post(START).json()
    expected = {i.pk: i.question_snapshot for i in QuizItem.objects.all()}
    QuizItem.objects.update(question_snapshot=None)

    backfill.forwards(apps, None)

    items = QuizItem.objects.filter(attempt_id=attempt["id"])
    assert {i.pk: i.question_snapshot for i in items} == expected
