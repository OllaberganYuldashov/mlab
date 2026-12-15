"""AGR-10 (#650): o'qituvchi o'z guruhi kursining mavzu testini talaba kabi ishlaydi.

Preview urinishi (`QuizAttempt.preview`) o'qituvchining o'zida; talabaning urinishlar limitiga va
raqamlariga ta'sir qilmaydi, rasmiy hisoblarga (yakuniy ball, jurnal, faollik, hisobotlar, karta,
progress) tushmaydi. To'g'ri javoblar faqat topshirilgandan keyin — talaba bilan bir xil.
"""

from __future__ import annotations

import io
import zipfile
from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import pytest
from django.core.cache import cache
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.courses.models import Course, QuizAttempt, Topic
from apps.grading import activity, final, gradebook
from apps.reports import card
from apps.reports.progress import topic_progress
from apps.reports.tables import group_report, student_report
from apps.sections.models import AccessWindow, Membership, Section
from tests.accounts.factories import make_user
from tests.courses.test_cnt_06_quiz import _bank, _correct_answers
from tests.sections.factories import decide_membership, make_course, make_membership, make_section

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def membership() -> Membership:
    course = make_course()
    course.quiz_questions, course.quiz_minutes, course.quiz_attempts = 3, 10, 2
    course.save()
    _bank(course)
    return decide_membership(
        make_membership(section=make_section(course=course), student=make_user())
    )


def _client(user: User | None = None) -> APIClient:
    client = APIClient()
    client.default_format = "json"
    if user is not None:
        client.force_authenticate(user)
    return client


def _base(section: Section | int) -> str:
    sid = section if isinstance(section, int) else section.pk
    return f"/api/sections/{sid}/preview"


def _start(client: APIClient, section: Section | int, code: str = "M01") -> Any:
    return client.post(f"{_base(section)}/topics/{code}/quiz/attempts")


def _attempt_url(section: Section | int, attempt_id: int, tail: str = "") -> str:
    return f"{_base(section)}/quiz/attempts/{attempt_id}{tail}"


def test_agr_10_instructor_takes_quiz_like_student(membership: Membership) -> None:
    section = membership.section
    instructor = section.instructor
    AccessWindow.objects.all().delete()  # a'zolik ham, oyna ham kerak emas
    client = _client(instructor)
    created = _start(client, section)
    assert created.status_code == 201
    attempt = created.json()
    assert attempt["number"] == 1
    assert len(attempt["questions"]) == 3
    # Topshirilmaguncha to'g'ri javob yo'q (talaba bilan bir xil qoida).
    assert all("answer" not in q and "correct" not in q for q in attempt["questions"])
    assert _start(client, section).status_code == 200  # ochiq urinish qaytadi (idempotent)
    answers = _correct_answers(attempt)
    first = dict(list(answers.items())[:1])
    saved = client.patch(_attempt_url(section, attempt["id"], "/answers"), {"answers": first})
    assert (saved.status_code, saved.json()["saved"]) == (200, 1)
    shown = client.get(_attempt_url(section, attempt["id"])).json()
    assert shown["questions"][0]["chosen"] == first["1"]
    assert all("answer" not in q for q in shown["questions"])
    done = client.post(_attempt_url(section, attempt["id"], "/submit"), {"answers": answers})
    assert done.status_code == 200
    body = done.json()
    assert (body["score"], body["max_score"]) == (3, 3)
    assert all(q["correct"] and "answer" in q for q in body["questions"])
    row = QuizAttempt.objects.get()
    assert (row.student_id, row.preview) == (instructor.pk, True)
    summary = client.get(f"{_base(section)}/topics/M01/quiz").json()
    assert summary["settings"] == {"questions": 3, "minutes": 10, "attempts": 2}
    assert summary["available_questions"] == 5
    assert (summary["used_attempts"], summary["active_attempt"]) == (1, None)
    assert [a["score"] for a in summary["attempts"]] == [3]
    # Talabaning o'z sahifasida hech narsa o'zgarmagan.
    mine = _client(membership.student).get("/api/course/topics/M01/quiz").json()
    assert (mine["used_attempts"], mine["attempts"]) == (0, [])


def test_agr_10_preview_attempts_ignore_student_limit(membership: Membership) -> None:
    section = membership.section
    client = _client(section.instructor)
    numbers = []
    for _ in range(3):  # kurs limiti 2 — preview'ga ta'sir qilmaydi
        attempt = _start(client, section).json()
        numbers.append(attempt["number"])
        client.post(_attempt_url(section, attempt["id"], "/submit"), {"answers": {}})
    assert numbers == [1, 2, 3]
    # Talaba o'z 2 ta urinishini to'liq ishlata oladi, raqamlari 1 dan.
    student = _client(membership.student)
    first = student.post("/api/course/topics/M01/quiz/attempts").json()
    assert first["number"] == 1


def test_agr_10_admin_previews_any_section(membership: Membership) -> None:
    admin = make_user(role=Role.ADMIN)
    assert _start(_client(admin), membership.section).status_code == 201
    assert QuizAttempt.objects.get().student_id == admin.pk


def test_agr_10_quiz_preview_idor(membership: Membership) -> None:
    section = membership.section
    foreign = make_section(course=section.course).instructor
    assert _start(_client(foreign), section).status_code == 404
    assert _client(foreign).get(f"{_base(section)}/topics/M01/quiz").status_code == 404
    assert _start(_client(membership.student), section).status_code == 403
    assert _start(_client(make_user(role=Role.STUDENT)), section).status_code == 403
    assert _start(_client(), section).status_code in (401, 403)
    assert QuizAttempt.objects.count() == 0

    own = _start(_client(section.instructor), section).json()["id"]
    peer = make_section(course=section.course)
    # Begona o'qituvchi o'z guruhi yo'lida ham, shu guruh yo'lida ham — 404.
    for url_section in (peer, section):
        for method, tail in (("get", ""), ("patch", "/answers"), ("post", "/submit")):
            response = getattr(_client(peer.instructor), method)(
                _attempt_url(url_section, own, tail), {"answers": {}}
            )
            assert response.status_code == 404, (url_section, method, tail)
    # Talaba preview urinishini o'z yo'lida ham ko'ra olmaydi.
    assert _client(membership.student).get(f"/api/course/quiz/attempts/{own}").status_code == 404
    # O'qituvchi talabaning urinishini preview yo'li orqali ocholmaydi.
    theirs = _client(membership.student).post("/api/course/topics/M01/quiz/attempts").json()["id"]
    assert _client(section.instructor).get(_attempt_url(section, theirs)).status_code == 404
    # O'z urinishi, lekin boshqa kursdagi o'z guruhi yo'li orqali — 404.
    other = make_section(course=make_course(), instructor=section.instructor)
    assert _client(section.instructor).get(_attempt_url(other, own)).status_code == 404
    assert QuizAttempt.objects.get(pk=own).submitted_at is None


def test_agr_10_unknown_topic_and_empty_bank(membership: Membership) -> None:
    section = membership.section
    client = _client(section.instructor)
    assert _start(client, section, "NOPE").status_code == 404
    other = make_section(course=make_course())
    _bank(other.course)  # begona guruh (boshqa o'qituvchi) — mavzu bor bo'lsa ham 404
    assert _start(client, other).status_code == 404
    Topic.objects.create(course=section.course, code="M02", title="T2", order=2)
    response = _start(client, section, "M02")
    assert (response.status_code, response.json()["code"]) == (409, "no_questions")


def test_agr_10_staff_with_regular_attempts_gets_409(membership: Membership) -> None:
    """Oldin talaba bo'lib test ishlagan xodim — preview raqamlari bilan aralashmaydi (409)."""
    former = membership.student
    _client(former).post("/api/course/topics/M01/quiz/attempts")
    User.objects.filter(pk=former.pk).update(role=Role.ADMIN)
    former.refresh_from_db()
    response = _start(_client(former), membership.section)
    assert (response.status_code, response.json()["code"]) == (409, "preview_unavailable")
    assert QuizAttempt.objects.filter(preview=True).count() == 0


def test_agr_10_db_rejects_preview_attempt_of_student(membership: Membership) -> None:
    topic = membership.section.course.topics.get(code="M01")
    deadline = timezone.now() + timedelta(minutes=10)
    with pytest.raises(IntegrityError), transaction.atomic():
        QuizAttempt.objects.create(
            student=membership.student, topic=topic, number=1, deadline=deadline, max_score=3,
            preview=True,
        )  # fmt: skip
    regular = QuizAttempt.objects.create(
        student=membership.student, topic=topic, number=1, deadline=deadline, max_score=3
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        QuizAttempt.objects.filter(pk=regular.pk).update(preview=True)
    instructor = membership.section.instructor
    preview = QuizAttempt.objects.create(
        student=instructor, topic=topic, number=1, deadline=deadline, max_score=3, preview=True
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        QuizAttempt.objects.filter(pk=preview.pk).update(student=make_user())


def _sheet(data: bytes) -> bytes:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return b"".join(
            z.read(n) for n in sorted(z.namelist()) if n.startswith("xl/") and n.endswith(".xml")
        )


def _outputs(section: Section, ids: list[int], now: Any) -> dict[str, Any]:
    course: Course = section.course
    cols = gradebook.columns(section)
    rows = gradebook.build(section)
    members = [card.load_student(section, i) for i in ids]
    return {
        "final": final.compute_many(course, ids),
        "gradebook": [gradebook.row_payload(r) for r in rows],
        "gradebook_xlsx": _sheet(gradebook.to_xlsx(section, cols, rows)),
        "activity": activity.activity_many(course, ids, now=now),
        "group_report": group_report(section),
        "student_report": [student_report(section, i) for i in ids],
        "card": [card.build(section, m) for m in members if m is not None],
        "progress": [topic_progress(m, section) for m in members if m is not None],
    }


def test_agr_10_quiz_preview_never_reaches_official_outputs(membership: Membership) -> None:
    """Xodim guruh a'zosi bo'lib qolgan bo'lsa ham (talaba edi, keyin rol o'zgardi) preview
    urinishi rasmiy chiqishlarga tushmaydi."""
    section = membership.section
    former = decide_membership(make_membership(section=section)).student
    User.objects.filter(pk=former.pk).update(role=Role.ADMIN)
    former.refresh_from_db()
    ids = [membership.student.pk, former.pk]
    now = timezone.now() + timedelta(days=1)
    before = _outputs(section, ids, now)
    assert len(before["card"]) == 2
    client = _client(former)
    attempt = _start(client, section).json()
    done = client.post(
        _attempt_url(section, attempt["id"], "/submit"), {"answers": _correct_answers(attempt)}
    )
    assert done.json()["score"] == 3
    after = _outputs(section, ids, now)
    for key, value in before.items():
        assert after[key] == value, key


@pytest.mark.django_db(transaction=True)
def test_agr_10_quiz_preview_migration_is_reversible() -> None:
    executor = MigrationExecutor(connection)
    executor.migrate([("courses", "0014_lecture_progress")])
    executor.loader.build_graph()
    executor.migrate([("courses", "0015_quizattempt_preview")])
    executor.loader.build_graph()
    executor.migrate([("courses", "0014_lecture_progress")])
    executor.loader.build_graph()
    executor.migrate([("courses", "0015_quizattempt_preview")])
    # Keyingi transaction testlari uchun sxema to'liq holatga qaytadi (#563).
    executor.loader.build_graph()
    executor.migrate(executor.loader.graph.leaf_nodes())
