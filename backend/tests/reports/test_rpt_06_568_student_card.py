"""RPT-06 (#568): o'qituvchi uchun "Talaba kartasi" API — faqat o'z guruhi.

- `GET /api/sections/{id}/students/{sid}/card` — profil, a'zolik tarixi (shu kurs), ballar va mavzu
  progressi, topshirishlar, testlar, sessiyalar (IP, qurilma), AI tutor savollari.
- `GET /api/sections/{id}/students/{sid}/feed` — faollik lentasi (sahifalar odam o'qiydigan
  yorliq bilan, lab hodisalari, topshirishlar), keyset paginatsiya.
IDOR: begona o'qituvchi, talabaning o'zi va boshqa guruh talabasi — 404; admin — ruxsat.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta
from decimal import Decimal
from typing import Any

import pytest
from django.core.cache import cache
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Profile, Role, User
from apps.courses.models import AiMode, QuizAttempt, Topic
from apps.grading.models import (
    Assignment,
    Level,
    StudentAssignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Variant,
)
from apps.labs.models import LabEvent, LabEventKind
from apps.monitoring import activity
from apps.monitoring.models import ActivityEvent, ActivityKind, UserSession
from apps.reports import card
from apps.sections.models import MembershipStatus, Section
from apps.tutor.models import TutorOutcome, TutorRequest
from tests.accounts.factories import make_user
from tests.sections.factories import make_course, make_instructor, make_membership, make_section

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def _student(section: Section, name: str = "Aliyev Ali") -> User:
    student = make_user(full_name=name)
    make_membership(section=section, student=student, status=MembershipStatus.APPROVED)
    return student


def _submit(student: User, assignment: Assignment, score: str, at: Any = None) -> Submission:
    record = StudentAssignment.objects.get_or_create(
        student=student,
        assignment=assignment,
        defaults={"variant": assignment.variants.first(), "level": Level.BASIC, "seed": 1},
    )[0]
    now = at or timezone.now()
    return Submission.objects.create(
        student_assignment=record,
        code="print('maxfiy kod')",
        status=SubmissionStatus.DONE,
        score=int(Decimal(score)),
        final_score=Decimal(score),
        result={"status": "ok", "tests": [{"name": "yashirin_test", "message": "sir"}]},
        started_at=now,
        finished_at=now,
        policy=SubmissionPolicy.ON_TIME,
        created_at=now,
    )


def _page(student: User, path: str, at: Any, session: UserSession | None = None) -> None:
    ActivityEvent.objects.create(
        user=student, session=session, kind=ActivityKind.PAGE_VIEW, path=path, at=at
    )


@pytest.fixture
def group() -> dict[str, Any]:
    section = make_section(name="ML-01")
    course = section.course
    topic = Topic.objects.create(course=course, code="M04", title="Regressiya", order=1)
    assignment = Assignment.objects.create(
        course=course, code="A04", title="Chiziqli regressiya", topic_code="M04", statement="s"
    )
    Variant.objects.create(assignment=assignment, level=Level.BASIC, number=1, params={})
    ali = _student(section)
    Profile.objects.create(user=ali, email="ali@example.uz", phone="+998901234567", bio="bio")
    return {"section": section, "topic": topic, "assignment": assignment, "ali": ali}


def _card_url(section: Section, student: User) -> str:
    return f"/api/sections/{section.pk}/students/{student.pk}/card"


def _feed_url(section: Section, student: User) -> str:
    return f"/api/sections/{section.pk}/students/{student.pk}/feed"


def _fill(g: dict[str, Any], student: User, n: int) -> None:
    """Har manbadan `n` ta yozuv (N+1 testi uchun)."""
    now = timezone.now()
    section, topic = g["section"], g["topic"]
    start = UserSession.objects.count()
    for i in range(start, start + n):
        session = UserSession.objects.create(
            user=student,
            session_key_hash=f"{student.pk:032x}{i:032x}",
            ip="10.0.0.1",
            device="desktop",
            browser="Chrome",
            os="Linux",
            started_at=now - timedelta(hours=i + 1),
            last_seen_at=now - timedelta(hours=i),
        )
        _page(student, "/topics/M04", now - timedelta(minutes=i), session)
        LabEvent.objects.create(
            student=student,
            section=section,
            topic=topic,
            kind=LabEventKind.PASTE,
            size=10,
            cell="c1",
            at=now - timedelta(minutes=i, seconds=30),
        )
        TutorRequest.objects.create(
            student=student,
            section=section,
            topic=topic,
            mode=AiMode.GUIDE,
            question=f"Savol {i}",
            answer="Javob",
            outcome=TutorOutcome.OK,
            prompt_version="v2",
        )
        QuizAttempt.objects.create(
            student=student,
            topic=topic,
            number=QuizAttempt.objects.filter(student=student, topic=topic).count() + 1,
            deadline=now,
            submitted_at=now,
            score=7,
            max_score=10,
        )
        _submit(student, g["assignment"], "80.00", at=now - timedelta(minutes=i, seconds=10))


# --- Ruxsat (IDOR) ------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["card", "feed"])
def test_rpt_06_568_own_instructor_and_admin_allowed(group: dict[str, Any], kind: str) -> None:
    section, ali = group["section"], group["ali"]
    url = _card_url(section, ali) if kind == "card" else _feed_url(section, ali)
    assert _client(section.instructor).get(url).status_code == 200
    admin = make_user(role=Role.ADMIN, direction=None)
    root = make_user(role=Role.SUPER_ADMIN, direction=None, is_superuser=True)
    for user in (admin, root):
        assert _client(user).get(url).status_code == 200


@pytest.mark.parametrize("kind", ["card", "feed"])
def test_rpt_06_568_foreign_users_get_404(group: dict[str, Any], kind: str) -> None:
    section, ali = group["section"], group["ali"]
    url = _card_url(section, ali) if kind == "card" else _feed_url(section, ali)
    assert _client(make_instructor()).get(url).status_code == 404  # begona o'qituvchi
    assert _client(ali).get(url).status_code in (403, 404)  # talabaning o'zi — xodim emas
    # O'z guruhining o'qituvchisi, lekin talaba boshqa guruhda (shu o'qituvchining o'zida ham).
    other = make_section(instructor=section.instructor, course=section.course)
    stranger = _student(other, "Begona")
    foreign = _card_url(section, stranger) if kind == "card" else _feed_url(section, stranger)
    assert _client(section.instructor).get(foreign).status_code == 404
    # Kutilayotgan (tasdiqlanmagan) a'zo — karta yo'q.
    pending = make_user()
    make_membership(section=section, student=pending)
    url = _card_url(section, pending) if kind == "card" else _feed_url(section, pending)
    assert _client(section.instructor).get(url).status_code == 404


def test_rpt_06_568_anonymous_is_rejected(group: dict[str, Any]) -> None:
    response = APIClient().get(_card_url(group["section"], group["ali"]))
    assert response.status_code in (401, 403)


# --- Karta tarkibi ------------------------------------------------------------------------------


def test_rpt_06_568_card_sections(group: dict[str, Any]) -> None:
    section, ali, topic = group["section"], group["ali"], group["topic"]
    _fill(group, ali, 1)
    # Boshqa talabaning yozuvlari kartaga tushmaydi.
    vali = _student(section, "Valiyev Vali")
    _fill(group, vali, 1)
    # Boshqa guruhdagi (boshqa kurs) AI savoli — bu guruh kartasiga kirmaydi.
    other = make_section(course=make_course())
    other_topic = Topic.objects.create(course=other.course, code="M04", title="X", order=1)
    TutorRequest.objects.create(
        student=ali,
        section=other,
        topic=other_topic,
        mode=AiMode.FULL,
        question="Boshqa guruh savoli",
        answer="J",
        outcome=TutorOutcome.OK,
        prompt_version="v2",
    )

    data = _client(section.instructor).get(_card_url(section, ali)).json()

    student = data["student"]
    assert student["full_name"] == "Aliyev Ali"
    assert student["hemis_id"] == ali.hemis_id
    assert (student["email"], student["phone"]) == ("ali@example.uz", "+998901234567")
    assert "bio" not in student
    assert "password" not in student

    assert [(m["section"], m["status"]) for m in data["memberships"]] == [("ML-01", "approved")]
    assert data["score"]["components"]
    assert [t["code"] for t in data["topics"]] == ["M04"]
    assert data["topics"][0]["lab"]["status"] == "submitted"

    (sub,) = data["submissions"]["items"]
    assert (sub["assignment"], sub["topic"], sub["final_score"]) == ("A04", "M04", "80.00")
    assert "code" not in sub  # kod va yashirin test natijasi yo'q
    assert "result" not in sub

    (quiz,) = data["quizzes"]["items"]
    assert (quiz["topic"], quiz["score"], quiz["max_score"]) == ("M04", 7, 10)

    (session,) = data["sessions"]["items"]
    assert (session["ip"], session["device"], session["browser"]) == (
        "10.0.0.1",
        "desktop",
        "Chrome",
    )
    assert "session_key_hash" not in session

    assert data["tutor"]["total"] == 1
    (question,) = data["tutor"]["items"]
    assert (question["topic"], question["question"], question["mode"]) == (
        "M04",
        "Savol 0",
        "guide",
    )
    assert topic.code == question["topic"]


def test_rpt_06_568_card_query_count_is_constant(group: dict[str, Any]) -> None:
    section, ali = group["section"], group["ali"]
    client = _client(section.instructor)
    _fill(group, ali, 1)
    with CaptureQueriesContext(connection) as small:
        assert client.get(_card_url(section, ali)).status_code == 200
    _fill(group, ali, 6)
    for i in range(5):
        _student(section, f"Talaba {i}")
    with CaptureQueriesContext(connection) as large:
        assert client.get(_card_url(section, ali)).status_code == 200
    assert len(large) == len(small)


# --- Faollik lentasi ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "label"),
    [
        ("/topics/M04", "Ma'ruza M04"),
        ("/topics/M04?step=3", "Ma'ruza M04, 3-qadam"),
        ("/topics/M04/quiz", "Test M04"),
        ("/labs/M04", "Laboratoriya M04"),
        ("/topics", "Ma'ruzalar"),
        ("/", "Bosh sahifa"),
        ("/my-scores", "/my-scores"),
        ("", ""),
    ],
)
def test_rpt_06_568_path_label(path: str, label: str) -> None:
    assert card.path_label(path) == label


def test_rpt_06_568_normalize_path_keeps_lecture_step_only() -> None:
    assert activity.normalize_path("/topics/M04?step=3") == "/topics/M04?step=3"
    assert activity.normalize_path("/topics/M04?foo=1&step=12#x") == "/topics/M04?step=12"
    assert activity.normalize_path("/topics/M04?step=abc") == "/topics/M04"
    assert activity.normalize_path("/topics/M04?step=99999") == "/topics/M04"
    assert activity.normalize_path("/topics/M01?foo=1&secret=abc#step-2") == "/topics/M01"


def test_rpt_06_568_feed_merges_sources_newest_first(group: dict[str, Any]) -> None:
    section, ali, topic = group["section"], group["ali"], group["topic"]
    now = timezone.now()
    _page(ali, "/topics/M04?step=3", now - timedelta(minutes=5))
    ActivityEvent.objects.create(user=ali, kind=ActivityKind.LOGIN, at=now - timedelta(minutes=6))
    LabEvent.objects.create(
        student=ali,
        section=section,
        topic=topic,
        kind=LabEventKind.PASTE,
        size=120,
        cell="c2",
        at=now - timedelta(minutes=3),
    )
    _submit(ali, group["assignment"], "75.00", at=now - timedelta(minutes=1))
    # Boshqa guruhdagi lab hodisasi va boshqa talaba sahifasi — lentada yo'q.
    other = make_section(course=section.course)
    LabEvent.objects.create(
        student=ali, section=other, topic=topic, kind=LabEventKind.PASTE, size=1, cell="c", at=now
    )
    _page(_student(section, "Vali"), "/labs/M04", now)

    data = _client(section.instructor).get(_feed_url(section, ali)).json()
    items = data["results"]
    assert [(i["source"], i["kind"], i["label"]) for i in items] == [
        ("submission", "lab", "Topshirish A04 (M04)"),
        ("lab", "paste", "Laboratoriya M04: joylashtirish"),
        ("page", "page_view", "Ma'ruza M04, 3-qadam"),
        ("page", "login", "Kirish"),
    ]
    assert items[1]["detail"] == {"size": 120}
    assert items[0]["detail"] == {"status": "done", "final_score": "75.00", "policy": "on_time"}
    assert data["next"] is None


def test_rpt_06_568_feed_keyset_pagination_is_stable(group: dict[str, Any]) -> None:
    section, ali, topic = group["section"], group["ali"], group["topic"]
    now = timezone.now()
    same = now - timedelta(minutes=10)  # bir xil vaqt — tartib (manba, id) bo'yicha barqaror
    for i in range(7):
        _page(ali, f"/labs/M0{i}", same if i < 3 else now - timedelta(minutes=i))
        LabEvent.objects.create(
            student=ali,
            section=section,
            topic=topic,
            kind=LabEventKind.TAB_HIDDEN,
            size=0,
            cell="",
            at=same if i < 2 else now - timedelta(minutes=i, seconds=1),
        )
    client = _client(section.instructor)
    seen: list[tuple[str, int]] = []
    url: str | None = _feed_url(section, ali) + "?limit=4"
    pages = 0
    while url:
        page = client.get(url).json()
        assert len(page["results"]) <= 4
        seen += [(i["source"], i["id"]) for i in page["results"]]
        url = page["next"]
        pages += 1
    assert pages == 4
    assert len(seen) == 14 == len(set(seen))
    ats = [i["at"] for i in client.get(_feed_url(section, ali) + "?limit=100").json()["results"]]
    assert ats == sorted(ats, reverse=True)
    # Ma'lumot qo'shilsa ham keyingi sahifa ko'rilganlarni takrorlamaydi.
    first = client.get(_feed_url(section, ali) + "?limit=4").json()
    _page(ali, "/topics", timezone.now())
    second = client.get(first["next"]).json()
    assert not {(i["source"], i["id"]) for i in second["results"]} & {
        (i["source"], i["id"]) for i in first["results"]
    }


@pytest.mark.parametrize(
    "cursor", ["xyz", "bm90LWEtY3Vyc29y", "YWJjfHBhZ2V8MQ", "MXxub3BlfDE", "OTl8cGFnZXww"]
)
def test_rpt_06_568_feed_bad_cursor_is_400(group: dict[str, Any], cursor: str) -> None:
    response = _client(group["section"].instructor).get(
        _feed_url(group["section"], group["ali"]) + f"?cursor={cursor}"
    )
    assert response.status_code == 400


def test_rpt_06_568_feed_query_count_is_constant(group: dict[str, Any]) -> None:
    section, ali = group["section"], group["ali"]
    client = _client(section.instructor)
    _fill(group, ali, 1)
    with CaptureQueriesContext(connection) as small:
        assert client.get(_feed_url(section, ali)).status_code == 200
    _fill(group, ali, 8)
    with CaptureQueriesContext(connection) as large:
        assert client.get(_feed_url(section, ali)).status_code == 200
    assert len(large) == len(small)


# --- Guruh eksporti kartadagi asosiy bo'limlarni qamraydi (RPT-01/02) ----------------------------


def test_rpt_06_568_group_export_covers_scores_and_activity(group: dict[str, Any]) -> None:
    from apps.reports import tables

    _submit(group["ali"], group["assignment"], "80.00")
    titles = [t.title for t in tables.group_report(group["section"])]
    assert titles == ["Natijalar", "Topshiriqlar", "Faollik"]
