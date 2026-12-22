"""LAB-14 (#723): "avval taxmin qil" bloki va tezkor savollarga birinchi javob serverda."""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from django.core.cache import cache
from django.db import IntegrityError, connection, transaction

from apps.accounts.models import User
from apps.courses import checks
from apps.courses.content import ContentError, apply, load_course
from apps.courses.models import Lecture, LectureCheck, LectureStep, Topic
from apps.sections.models import Membership
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import decide_membership, make_course, make_membership

pytestmark = pytest.mark.django_db

URL = "/api/course/topics/M01/lecture"
PREDICT = {
    "question": "lr=1.5 bo'lsa nima bo'ladi?",
    "options": ["Silliq kamayadi", "Tebranib o'sadi", "O'zgarmaydi"],
    "answer": 1,
    "explain": "izoh-siri: qadam juda katta",
    "run": "plot_gd(lr=1.5)",
}
QUIZ = {"question": "MSE nima?", "options": ["Xato", "Ball"], "answer": 0, "explain": "quiz-izoh"}


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _lecture(member: Membership) -> Topic:
    topic = Topic.objects.get(course=member.section.course, code="M01")
    lecture = Lecture.objects.create(topic=topic, title="Ma'ruza")
    LectureStep.objects.create(lecture=lecture, order=1, title="Matn", body="Kirish")
    LectureStep.objects.create(lecture=lecture, order=2, title="Taxmin", predict=PREDICT)
    LectureStep.objects.create(lecture=lecture, order=3, title="Savol", question=QUIZ)
    return topic


@pytest.fixture
def lab() -> Membership:
    member = _approved()
    _lecture(member)
    return member


def _steps(user: User) -> list[dict[str, Any]]:
    response = _client(user).get(URL)
    assert response.status_code == 200
    steps: list[dict[str, Any]] = response.json()["steps"]
    return steps


def _answer(user: User, key: str, chosen: Any) -> Any:
    return _client(user).post(f"{URL}/checks", {"key": key, "chosen": chosen}, format="json")


# --- to'g'ri javob faqat javobdan keyin ----------------------------------------------------------


def test_lab_14_predict_answer_hidden_until_answered(lab: Membership) -> None:
    text, predict, quiz = _steps(lab.student)
    assert (text["question"], text["predict"], text["check_key"], text["check"]) == (None,) * 4
    assert predict["predict"] == {k: PREDICT[k] for k in ("question", "options", "run")}
    assert predict["check"] is None
    assert "izoh-siri" not in json.dumps(predict)
    assert quiz["question"] == QUIZ  # #731 gacha brauzer o'zi tekshiradi
    assert quiz["check"] is None

    response = _answer(lab.student, predict["check_key"], 0)
    expected = {"chosen": 0, "correct": False, "answer": 1, "explain": PREDICT["explain"]}
    assert (response.status_code, response.json()) == (200, expected)
    assert _steps(lab.student)[1]["check"] == expected


def test_lab_14_first_answer_is_kept(lab: Membership) -> None:
    key = _steps(lab.student)[2]["check_key"]
    assert _answer(lab.student, key, 1).json()["correct"] is False
    again = _answer(lab.student, key, 0).json()
    assert (again["chosen"], again["correct"]) == (1, False)
    row = LectureCheck.objects.get()
    assert (row.student_id, row.chosen, row.correct) == (lab.student_id, 1, False)


def test_lab_14_key_does_not_depend_on_answer() -> None:
    """Kalit brauzerga boradi: javob unga kirsa, 6 variantni sinab topib olish mumkin bo'lardi."""
    assert checks.question_key(QUIZ) == checks.question_key({**QUIZ, "answer": 1, "explain": ""})
    assert checks.question_key(QUIZ) != checks.question_key({**QUIZ, "options": ["Xato", "Son"]})


def test_lab_14_instructor_sees_answer_but_cannot_submit(lab: Membership) -> None:
    step = _steps(lab.section.instructor)[1]
    assert step["check"] == {
        "chosen": None,
        "correct": None,
        "answer": 1,
        "explain": PREDICT["explain"],
    }
    assert _answer(lab.section.instructor, step["check_key"], 1).status_code == 403
    assert not LectureCheck.objects.exists()


# --- begona foydalanuvchi va validatsiya ---------------------------------------------------------


def test_lab_14_answers_are_private_to_student(lab: Membership) -> None:
    mate = decide_membership(make_membership(section=lab.section, student=make_user()))
    key = _steps(lab.student)[1]["check_key"]
    body = {"key": key, "chosen": 1, "student": mate.student_id}
    assert _client(lab.student).post(f"{URL}/checks", body, format="json").status_code == 200
    assert LectureCheck.objects.get().student_id == lab.student_id
    assert _steps(mate.student)[1]["check"] is None


def test_lab_14_stranger_and_foreign_topic_rejected(lab: Membership) -> None:
    key = _steps(lab.student)[1]["check_key"]
    assert _answer(make_user(), key, 1).status_code == 403
    Topic.objects.create(course=make_course(), code="M77", title="X", order=1)
    url = "/api/course/topics/M77/lecture/checks"
    body = {"key": key, "chosen": 1}
    assert _client(lab.student).post(url, body, format="json").status_code == 404
    assert not LectureCheck.objects.exists()


@pytest.mark.parametrize("chosen", [-1, 3, 6, "a", None])
def test_lab_14_invalid_choice_rejected(lab: Membership, chosen: Any) -> None:
    key = _steps(lab.student)[1]["check_key"]
    assert _answer(lab.student, key, chosen).status_code == 400
    assert not LectureCheck.objects.exists()


def test_lab_14_changed_question_is_conflict(lab: Membership) -> None:
    key = _steps(lab.student)[1]["check_key"]
    LectureStep.objects.filter(order=2).update(predict={**PREDICT, "question": "Yangi savol?"})
    response = _answer(lab.student, key, 1)
    assert (response.status_code, response.json()["code"]) == (409, "question_changed")
    assert _answer(lab.student, "../x", 1).status_code == 400


def test_lab_14_answer_survives_step_reordering(lab: Membership) -> None:
    """Import qadamni tartib bo'yicha yangilaydi: javob savol bilan birga ko'chishi kerak."""
    _answer(lab.student, _steps(lab.student)[2]["check_key"], 0)
    LectureStep.objects.filter(order=3).delete()
    LectureStep.objects.filter(order=1).update(question=QUIZ)
    first, second = _steps(lab.student)
    assert first["check"]["chosen"] == 0
    assert second["check"] is None


@pytest.mark.django_db(transaction=True)
def test_lab_14_parallel_answers_keep_one() -> None:
    member = _approved()
    topic = _lecture(member)
    barrier = threading.Barrier(4)
    seen: list[int] = []

    def send(chosen: int) -> None:
        try:
            barrier.wait(timeout=5)
            seen.append(checks.answer(member.student, topic, PREDICT, chosen % 3).chosen)
        finally:
            connection.close()

    threads = [threading.Thread(target=send, args=(i,)) for i in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert seen == [LectureCheck.objects.get().chosen] * 4


@pytest.mark.parametrize("bad", [{"question_key": "x" * 32}, {"chosen": 6}, {}])
def test_lab_14_db_constraints(lab: Membership, bad: dict[str, Any]) -> None:
    row: dict[str, Any] = {
        "student": lab.student,
        "topic": Topic.objects.get(code="M01"),
        "question_key": "a" * 32,
        "chosen": 0,
        "correct": True,
    }
    LectureCheck.objects.create(**row)
    with pytest.raises(IntegrityError), transaction.atomic():
        LectureCheck.objects.create(**{**row, **bad})


# --- import --------------------------------------------------------------------------------------

BLOCK = """```predict
question: "Natija?"
options: ["1", "2"]
answer: B
run: |
  print(1 + 1)
explain: "1 + 1 = 2"
```"""


def _course(root: Path, step: str) -> Path:
    topic = root / "topics/M01-kirish"
    topic.mkdir(parents=True, exist_ok=True)
    (root / "course.yaml").write_text("slug: ml\ntitle: ML\nversion: '1'\n", encoding="utf-8")
    (topic / "meta.yaml").write_text("code: M01\ntitle: Kirish\norder: 1\n", encoding="utf-8")
    (topic / "lecture.md").write_text(f"# Kirish\n\n## Qadam\n\n{step}\n", encoding="utf-8")
    return root


def test_lab_14_import_predict_block(tmp_path: Path) -> None:
    data = load_course(_course(tmp_path, f"Matn\n\n{BLOCK}"))
    apply(data)
    step = LectureStep.objects.get()
    assert step.predict == {
        "question": "Natija?",
        "options": ["1", "2"],
        "answer": 1,
        "explain": "1 + 1 = 2",
        "run": "print(1 + 1)",
    }
    assert (step.body, step.question) == ("Matn", None)  # blok matnda qolmaydi
    assert not apply(data).changed  # idempotent
    assert apply(load_course(_course(tmp_path, "Matn"))).updated["step"] == 1
    assert LectureStep.objects.get().predict is None


@pytest.mark.parametrize(
    ("step", "message"),
    [
        (BLOCK.replace("run: |\n  print(1 + 1)\n", ""), "'run'"),
        (BLOCK.replace("print(1 + 1)", "print(1 +"), "sintaksis"),
        (BLOCK.replace('explain: "1 + 1 = 2"\n', ""), "'explain'"),
        (BLOCK.replace("answer: B", "answer: C"), "predict: 'answer'"),
        (BLOCK.replace("answer: B", "answer: B\nskills: [x]"), "noma'lum kalit 'skills'"),
        (f"{BLOCK}\n\n{BLOCK}", "faqat bitta"),
        (
            f"{BLOCK}\n\n```quiz\nquestion: S?\noptions: [a, b]\nanswer: A\n```",
            "faqat bitta",
        ),
        ("```quiz\nquestion: S?\noptions: [a, b]\nanswer: A\nrun: x\n```", "quiz: noma'lum"),
    ],
)
def test_lab_14_invalid_predict_block_rejected(tmp_path: Path, step: str, message: str) -> None:
    with pytest.raises(ContentError, match=message):
        load_course(_course(tmp_path, step))
