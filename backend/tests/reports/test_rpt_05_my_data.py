"""RPT-05 (#313): "Mening ma'lumotlarim" API — faqat o'z ma'lumotini ko'rish va yuklab olish.

`GET /api/me/data` — ko'rish (har ro'yxat: jami soni + oxirgi yozuvlar, kod va daftarsiz);
`GET /api/me/data/export` — to'liq JSON fayl (kod va daftarlar bilan), alohida tezlik cheklovi.
IDOR: URL'da id yo'q; boshqa talabaning yozuvlari (va `?user_id=`) javobga hech qachon tushmaydi.
Ichki maydonlar (parol xeshi, sessiya kaliti xeshi, yashirin test natijasi, seed, o'qituvchi
halollik izohi) — hech bir javobda yo'q.
"""

from __future__ import annotations

import hashlib
import json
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

from apps.accounts.models import Consent, Profile, User
from apps.chat.models import ChatMessage, MessageScope
from apps.courses.models import AiMode, QuizAttempt, Topic
from apps.grading.models import (
    Assignment,
    FinalGrade,
    Level,
    StudentAssignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    Variant,
)
from apps.labs.models import IntegrityNote, LabEvent, LabEventKind, LabWork
from apps.monitoring.models import ActivityEvent, ActivityKind, InstructorMessage, UserSession
from apps.reports import my_data
from apps.sections.models import MembershipStatus, Section
from apps.tutor.models import TutorOutcome, TutorRequest
from tests.accounts.factories import make_user
from tests.sections.factories import make_membership, make_section
from tests.test_nfr_08_openapi_contract import _check, openapi  # noqa: F401

pytestmark = pytest.mark.django_db

VIEW_URL = "/api/me/data"
EXPORT_URL = "/api/me/data/export"
HIDDEN_SECRET = "HIDDEN-TEST-SECRET-42"
NOTE_SECRET = "o'qituvchi ichki izohi 7f3a"
SESSION_HASH = "a" * 64


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _client(user: User | None = None) -> APIClient:
    client = APIClient()
    if user is not None:
        client.force_authenticate(user)
    return client


def _fill(student: User, section: Section, topic: Topic, assignment: Assignment, tag: str) -> None:
    """Talabaning har turdagi yozuvi; `tag` — javobda qidiriladigan noyob belgi."""
    now = timezone.now()
    Profile.objects.create(user=student, bio=f"bio-{tag}", email=f"{tag}@example.com")
    Consent.objects.create(user=student, policy_version="2026-11-22")
    record = StudentAssignment.objects.create(
        student=student,
        assignment=assignment,
        variant=assignment.variants.get(),
        level=Level.BASIC,
        seed=987654321,
    )
    Submission.objects.create(
        student_assignment=record,
        code=f"print('code-{tag}')",
        status=SubmissionStatus.DONE,
        score=80,
        final_score=Decimal("80.00"),
        result={
            "status": "ok",
            "tests": [{"step": "s1", "kind": "hidden", "name": HIDDEN_SECRET, "passed": False}],
        },
        started_at=now,
        finished_at=now,
        policy=SubmissionPolicy.ON_TIME,
    )
    QuizAttempt.objects.create(
        student=student,
        topic=topic,
        number=1,
        deadline=now,
        submitted_at=now,
        score=7,
        max_score=10,
    )
    FinalGrade.objects.create(
        student=student,
        course=section.course,
        section=section,
        recommended_score=Decimal("71.50"),
        confirmed_score=Decimal("72.00"),
        reason=f"reason-{tag}",
        confirmed_by=section.instructor,
        confirmed_at=now,
    )
    session = UserSession.objects.create(
        user=student,
        session_key_hash=SESSION_HASH if tag == "ali" else hashlib.sha256(tag.encode()).hexdigest(),
        ip="10.0.0.7" if tag == "ali" else "10.9.9.9",
        device="desktop",
        browser=f"browser-{tag}",
        os="Linux",
        started_at=now - timedelta(minutes=30),
        last_seen_at=now,
    )
    ActivityEvent.objects.create(
        user=student, session=session, kind=ActivityKind.PAGE_VIEW, path=f"/page-{tag}", at=now
    )
    LabEvent.objects.create(
        student=student, section=section, topic=topic, kind=LabEventKind.PASTE, size=120, cell="1"
    )
    LabWork.objects.create(
        student=student, section=section, topic=topic, notebook={"cells": [f"nb-{tag}"]}
    )
    ChatMessage.objects.create(
        section=section, author=student, scope=MessageScope.SECTION, text=f"chat-{tag}"
    )
    InstructorMessage.objects.create(
        section=section,
        topic=topic,
        student=student,
        sender=section.instructor,
        text=f"teacher-msg-{tag}",
    )
    TutorRequest.objects.create(
        student=student,
        section=section,
        topic=topic,
        mode=AiMode.GUIDE,
        question=f"question-{tag}",
        answer=f"answer-{tag}",
        outcome=TutorOutcome.OK,
        prompt_version="v1",
    )
    IntegrityNote.objects.create(
        section=section,
        topic=topic,
        student=student,
        author=section.instructor,
        text=f"{NOTE_SECRET} {tag}",
    )


@pytest.fixture
def world() -> dict[str, Any]:
    section = make_section(name="ML-01")
    topic = Topic.objects.create(course=section.course, code="M01", title="Kirish", order=1)
    assignment = Assignment.objects.create(
        course=section.course, code="A01", title="Regressiya", topic_code="M01", statement="s"
    )
    Variant.objects.create(assignment=assignment, level=Level.BASIC, number=1, params={})
    ali = make_user(full_name="Aliyev Ali")
    vali = make_user(full_name="Valiyev Vali")
    for student, tag in ((ali, "ali"), (vali, "vali")):
        make_membership(section=section, student=student, status=MembershipStatus.APPROVED)
        _fill(student, section, topic, assignment, tag)
    return {"section": section, "ali": ali, "vali": vali}


def test_rpt_05_anonymous_is_rejected() -> None:
    assert _client().get(VIEW_URL).status_code in (401, 403)
    assert _client().get(EXPORT_URL).status_code in (401, 403)


def test_rpt_05_view_contains_own_data(world: dict[str, Any]) -> None:
    ali: User = world["ali"]
    response = _client(ali).get(VIEW_URL)
    assert response.status_code == 200
    assert response["Cache-Control"] == "no-store"
    data = response.json()
    assert data["account"]["hemis_id"] == ali.hemis_id
    assert data["account"]["full_name"] == "Aliyev Ali"
    assert data["account"]["direction"] == ali.direction.name  # type: ignore[union-attr]
    assert data["profile"]["bio"] == "bio-ali"
    assert data["profile"]["email"] == "ali@example.com"
    assert data["consents"]["items"][0]["policy_version"] == "2026-11-22"
    assert data["memberships"]["items"][0]["section"] == "ML-01"
    assert data["memberships"]["items"][0]["status"] == MembershipStatus.APPROVED

    results = data["results"]
    assert results["score"] is not None
    assert results["score"]["max"] == 100
    assert results["final_grades"]["items"][0]["confirmed_score"] == "72.00"
    assert results["quizzes"]["items"][0] == {
        "topic": "M01",
        "number": 1,
        "started_at": results["quizzes"]["items"][0]["started_at"],
        "submitted_at": results["quizzes"]["items"][0]["submitted_at"],
        "score": 7,
        "max_score": 10,
    }
    sub = results["submissions"]["items"][0]
    assert sub["assignment"] == "A01"
    assert sub["final_score"] == "80.00"
    assert "code" not in sub  # ko'rishda kod yo'q — faqat eksportda

    activity = data["activity"]
    assert activity["sessions"]["items"][0]["ip"] == "10.0.0.7"
    assert activity["sessions"]["items"][0]["online_seconds"] >= 1799
    assert activity["events"]["items"][0]["path"] == "/page-ali"
    assert activity["lab_events"]["items"][0]["kind"] == LabEventKind.PASTE
    assert data["lab_works"]["items"][0]["topic"] == "M01"
    assert "notebook" not in data["lab_works"]["items"][0]
    assert data["chat_messages"]["items"][0]["text"] == "chat-ali"
    assert data["instructor_messages"]["items"][0]["text"] == "teacher-msg-ali"
    tutor = data["tutor_requests"]["items"][0]
    assert (tutor["question"], tutor["answer"]) == ("question-ali", "answer-ali")


def test_rpt_05_export_is_full_json_attachment(world: dict[str, Any]) -> None:
    response = _client(world["ali"]).get(EXPORT_URL)
    assert response.status_code == 200
    assert response["Content-Type"].startswith("application/json")
    assert response["Content-Disposition"].startswith('attachment; filename="mlab-')
    assert response["Cache-Control"] == "no-store"
    data = json.loads(response.content)
    assert data["results"]["submissions"]["items"][0]["code"] == "print('code-ali')"
    assert data["lab_works"]["items"][0]["notebook"] == {"cells": ["nb-ali"]}
    assert data["export"]["complete"] is True


@pytest.mark.parametrize("url", [VIEW_URL, EXPORT_URL])
def test_rpt_05_other_student_data_never_leaks(world: dict[str, Any], url: str) -> None:
    """IDOR: begona talabaning id'si so'rovda bo'lsa ham faqat o'z ma'lumoti qaytadi."""
    vali: User = world["vali"]
    response = _client(world["ali"]).get(url, {"user_id": vali.pk, "student_id": vali.pk})
    assert response.status_code == 200
    body = response.content.decode()
    for marker in ("vali", vali.hemis_id, "10.9.9.9", "Valiyev"):
        assert marker not in body, marker


@pytest.mark.parametrize("url", [VIEW_URL, EXPORT_URL])
def test_rpt_05_internal_fields_are_excluded(world: dict[str, Any], url: str) -> None:
    ali: User = world["ali"]
    body = _client(ali).get(url).content.decode()
    for secret in (ali.password, SESSION_HASH, HIDDEN_SECRET, "987654321", NOTE_SECRET):
        assert secret not in body, secret
    data = json.loads(body)
    assert "session_key_hash" not in data["activity"]["sessions"]["items"][0]
    assert "seed" not in data["results"]["submissions"]["items"][0]
    assert "result" not in data["results"]["submissions"]["items"][0]


def test_rpt_05_view_lists_are_capped_export_is_not(
    world: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    ali: User = world["ali"]
    monkeypatch.setattr(my_data, "VIEW_LIMIT", 2)
    session = UserSession.objects.get(user=ali)
    now = timezone.now()
    ActivityEvent.objects.bulk_create(
        ActivityEvent(
            user=ali,
            session=session,
            kind=ActivityKind.PAGE_VIEW,
            path=f"/p{i}",
            at=now + timedelta(seconds=i),
        )
        for i in range(4)
    )
    view = _client(ali).get(VIEW_URL).json()["activity"]["events"]
    assert view["total"] == 5
    assert [e["path"] for e in view["items"]] == ["/p3", "/p2"]  # eng yangilari
    export = json.loads(_client(ali).get(EXPORT_URL).content)["activity"]["events"]
    assert export["total"] == 5
    assert len(export["items"]) == 5


def test_rpt_05_export_is_throttled(world: dict[str, Any], settings: Any) -> None:
    settings.MY_DATA_EXPORT_RATE = "2/hour"
    client = _client(world["ali"])
    assert client.get(EXPORT_URL).status_code == 200
    assert client.get(EXPORT_URL).status_code == 200
    assert client.get(EXPORT_URL).status_code == 429
    assert client.get(VIEW_URL).status_code == 200  # ko'rish eksport limitiga kirmaydi
    assert (
        _client(world["vali"]).get(EXPORT_URL).status_code == 200
    )  # limit — foydalanuvchi bo'yicha


def test_rpt_05_student_without_group_and_instructor_get_own_data(world: dict[str, Any]) -> None:
    lonely = make_user(full_name="Yolg'iz Talaba")
    data = _client(lonely).get(VIEW_URL).json()
    assert data["results"]["score"] is None
    assert data["memberships"] == {"total": 0, "items": []}
    assert data["profile"] == {"bio": "", "email": "", "phone": "", "photo_url": None}

    instructor: User = world["section"].instructor
    data = _client(instructor).get(VIEW_URL).json()
    assert data["account"]["hemis_id"] == instructor.hemis_id
    assert data["memberships"]["total"] == 0
    assert data["results"]["score"] is None


def _queries(client: APIClient, url: str) -> int:
    with CaptureQueriesContext(connection) as ctx:
        assert client.get(url).status_code == 200
    return len(ctx.captured_queries)


def test_rpt_05_query_count_does_not_grow_with_rows(world: dict[str, Any]) -> None:
    """N+1 yo'q: yozuvlar ko'paysa ham so'rovlar soni o'zgarmaydi (ko'rish va eksport)."""
    ali: User = world["ali"]
    section: Section = world["section"]
    client = _client(ali)
    before = {url: _queries(client, url) for url in (VIEW_URL, EXPORT_URL)}
    assignment = Assignment.objects.get(code="A01")
    for i in range(5):
        t = Topic.objects.create(
            course=section.course, code=f"M{i + 2:02d}", title="t", order=i + 2
        )
        _fill(make_user(), section, t, assignment, f"x{i}")  # boshqa talaba — ta'sir qilmasin
        LabWork.objects.create(student=ali, section=section, topic=t, notebook={})
        LabEvent.objects.create(
            student=ali, section=section, topic=t, kind=LabEventKind.PASTE, size=1
        )
        ChatMessage.objects.create(
            section=section, author=ali, scope=MessageScope.LAB, topic=t, text="m"
        )
        InstructorMessage.objects.create(
            section=section, topic=t, student=ali, sender=section.instructor, text="t"
        )
        QuizAttempt.objects.create(
            student=ali, topic=t, number=1, deadline=timezone.now(), max_score=10
        )
        TutorRequest.objects.create(
            student=ali,
            section=section,
            topic=t,
            mode=AiMode.GUIDE,
            question="q",
            answer="a",
            outcome=TutorOutcome.OK,
            prompt_version="v1",
        )
    cache.clear()  # eksport limiti
    after = {url: _queries(client, url) for url in (VIEW_URL, EXPORT_URL)}
    assert after == before


@pytest.mark.parametrize("url", [VIEW_URL, EXPORT_URL])
def test_rpt_05_response_matches_openapi(
    world: dict[str, Any],
    openapi: dict[str, Any],  # noqa: F811
    url: str,
) -> None:
    """NFR-08: javob `docs/openapi.yaml` sxemasiga aynan mos (frontend #314 `schema.d.ts` dan)."""
    response = _client(world["ali"]).get(url)
    assert response.status_code == 200
    _check(openapi, url, json.loads(response.content))
