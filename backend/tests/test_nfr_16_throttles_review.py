"""NFR-16 (#437): yetishmayotgan yozish cheklovlari va LabHelpView GET istisnosi."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from django.core.cache import cache

from apps.accounts.models import Role
from apps.courses.models import Question, Topic
from apps.grading import service
from apps.grading.content import import_labs
from apps.grading.models import Assignment
from tests.accounts.factories import make_user
from tests.grading.test_agr_02_submit_api import _post
from tests.grading.test_agr_07_assignment_import import content  # noqa: F401
from tests.grading.test_int_02_understanding import QUESTIONS
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import decide_membership, make_membership, make_section

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def test_nfr_16_quiz_start_answers_submit_are_throttled(settings: object) -> None:
    settings.QUIZ_START_RATE = "2/min"  # type: ignore[attr-defined]
    settings.QUIZ_ANSWERS_RATE = "2/min"  # type: ignore[attr-defined]
    settings.QUIZ_SUBMIT_RATE = "2/min"  # type: ignore[attr-defined]

    lab = _approved()
    course = lab.section.course
    course.quiz_questions, course.quiz_minutes, course.quiz_attempts = 2, 10, 5
    course.save()
    topic = Topic.objects.get(course=course, code="M01")
    for i in range(3):
        Question.objects.create(
            topic=topic,
            key=f"{i:064x}",
            text=f"S{i}",
            options=["A", "B"],
            answer=0,
            position=i + 1,
        )
    client = _client(lab.student)

    start_url = "/api/course/topics/M01/quiz/attempts"
    r1 = client.post(start_url)
    assert r1.status_code == 201
    attempt_id = r1.json()["id"]

    # QuizAnswersThrottle: 2 ta PATCH ruxsat, 3-si 429
    ans_url = f"/api/course/quiz/attempts/{attempt_id}/answers"
    assert client.patch(ans_url, {"answers": {"1": 0}}, format="json").status_code == 200
    assert client.patch(ans_url, {"answers": {"2": 0}}, format="json").status_code == 200
    assert client.patch(ans_url, {"answers": {"1": 1}}, format="json").status_code == 429

    # QuizSubmitThrottle: 2 ta POST (1-si topshiradi, 2-si 409) va 3-si 429
    sub_url = f"/api/course/quiz/attempts/{attempt_id}/submit"
    assert client.post(sub_url, {"answers": {"1": 0, "2": 0}}, format="json").status_code == 200
    assert client.post(sub_url, {"answers": {"1": 0}}, format="json").status_code != 429
    assert client.post(sub_url, {"answers": {"1": 0}}, format="json").status_code == 429

    # QuizStartThrottle: 2-urinish ochiladi, 3-si 429
    assert client.post(start_url).status_code == 201
    assert client.post(start_url).status_code == 429


def test_nfr_16_submission_answers_is_throttled(settings: object, content: object) -> None:  # noqa: F811
    settings.SUBMISSION_ANSWERS_RATE = "2/min"  # type: ignore[attr-defined]
    from pathlib import Path

    cdir = Path(content)  # type: ignore[arg-type]
    for file in (cdir / "labs/A01-pandas/variants").glob("*.yaml"):
        file.write_text(file.read_text(encoding="utf-8") + QUESTIONS, encoding="utf-8")
    lab = _approved()
    Topic.objects.create(course=lab.section.course, code="M02", title="T2", order=2)
    import_labs(cdir, lab.section.course)
    Assignment.objects.update(topic_code="M01")

    sid = _post(lab).json()["id"]
    service.grade(sid)
    client = _client(lab.student)
    url = f"/api/submissions/{sid}/answers"
    # Noto'g'ri formatda ham throttle ishlaydi (check_throttles view'dan oldin)
    assert client.post(url, {"answers": [99]}, format="json").status_code != 429
    assert client.post(url, {"answers": [99]}, format="json").status_code != 429
    assert client.post(url, {"answers": [99]}, format="json").status_code == 429


def test_nfr_16_instructor_limit_patch_is_throttled(settings: object) -> None:
    settings.INSTRUCTOR_LIMIT_RATE = "2/min"  # type: ignore[attr-defined]
    admin = make_user(role=Role.ADMIN, direction=None)
    instructor = make_user(role=Role.INSTRUCTOR, direction=None, student_limit=30)
    client = _client(admin)
    url = f"/api/instructors/{instructor.pk}"
    assert client.patch(url, {"student_limit": 31}, format="json").status_code == 200
    assert client.patch(url, {"student_limit": 32}, format="json").status_code == 200
    assert client.patch(url, {"student_limit": 33}, format="json").status_code == 429


def test_nfr_16_section_message_is_throttled(settings: object) -> None:
    settings.SECTION_MESSAGE_RATE = "2/min"  # type: ignore[attr-defined]
    lab = _approved()
    client = _client(lab.section.instructor)
    url = f"/api/sections/{lab.section_id}/monitoring/messages"
    body = {"student": lab.student_id, "topic": "M01", "text": "Salom"}
    assert client.post(url, body, format="json").status_code == 201
    assert client.post(url, body, format="json").status_code == 201
    assert client.post(url, body, format="json").status_code == 429


def test_nfr_16_section_announcements_and_chat_post_throttled_but_get_allowed(
    settings: object,
) -> None:
    settings.SECTION_ANNOUNCEMENT_RATE = "2/min"  # type: ignore[attr-defined]
    settings.SECTION_CHAT_RATE = "2/min"  # type: ignore[attr-defined]
    section = make_section()
    decide_membership(make_membership(section=section, student=make_user()))
    client = _client(section.instructor)

    ann_url = f"/api/sections/{section.pk}/announcements"
    assert client.post(ann_url, {"text": "E1"}, format="json").status_code == 201
    assert client.post(ann_url, {"text": "E2"}, format="json").status_code == 201
    assert client.post(ann_url, {"text": "E3"}, format="json").status_code == 429
    # GET cheklanmaydi (hatto limit tugagan bo'lsa ham)
    assert client.get(ann_url).status_code == 200

    chat_url = f"/api/sections/{section.pk}/chat"
    assert client.post(chat_url, {"text": "C1"}, format="json").status_code == 201
    assert client.post(chat_url, {"text": "C2"}, format="json").status_code == 201
    assert client.post(chat_url, {"text": "C3"}, format="json").status_code == 429
    assert client.get(chat_url).status_code == 200


def test_nfr_16_lab_help_get_does_not_exhaust_heartbeat_bucket(settings: object) -> None:
    settings.LAB_ACTIVITY_RATE = "2/min"  # type: ignore[attr-defined]
    lab = _approved()
    client = _client(lab.student)

    for _ in range(10):
        assert client.get("/api/labs/M01/help").status_code == 200

    # GET help dan keyin ham 2 ta POST activity bemalol o'tadi
    assert client.post("/api/labs/M01/activity", {}, format="json").status_code == 204
    assert client.post("/api/labs/M01/activity", {}, format="json").status_code == 204
    # 3-POST (help yoki activity) cheklanadi
    assert client.post("/api/labs/M01/help").status_code == 429
