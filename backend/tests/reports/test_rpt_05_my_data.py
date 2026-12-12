"""RPT-05 (#313, #567): "Mening ma'lumotlarim" API — talaba o'z ma'lumotini 5 bo'limda ko'radi.

`GET /api/me/data` — aynan 5 bo'lim: `profile` (profil va akkaunt), `membership` (guruh va
a'zolik), `scores` (ballar), `activity` (faollik va sessiyalar), `certificates` (sertifikat).
Har ro'yxat — jami soni + oxirgi yozuvlar. JSON eksport (`/api/me/data/export`) olib tashlangan
(DECISIONS 2026-12-10).
Sahifaga chiqmaydi: kod, daftar mazmuni, chat matni, o'qituvchi xabarlari, AI murojaatlari.
IDOR: URL'da id yo'q; boshqa talabaning yozuvlari (va `?user_id=`) javobga hech qachon tushmaydi.
Ichki maydonlar (parol xeshi, sessiya kaliti xeshi, yashirin test natijasi, seed, o'qituvchi
halollik izohi, sertifikat tekshirish kaliti) — javobda yo'q.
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
from apps.certificates.models import Certificate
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
SECTIONS = ["profile", "membership", "scores", "activity", "certificates"]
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
    Certificate.objects.create(
        student=student,
        course=section.course,
        section=section,
        number=f"MLAB-2026-{tag.upper():0>8}"[:18],
        token=f"cert-token-{tag}-" + "z" * 20,
        score=Decimal("95.00"),
        full_name=student.full_name,
        course_title=section.course.title,
        instructor_name=section.instructor.full_name,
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


def test_rpt_05_567_export_endpoint_is_removed(world: dict[str, Any]) -> None:
    # DECISIONS 2026-12-10: JSON eksport yo'q — kirish huquqi sahifa orqali.
    assert _client(world["ali"]).get(EXPORT_URL).status_code == 404


def test_rpt_05_567_response_has_exactly_five_sections(world: dict[str, Any]) -> None:
    data = _client(world["ali"]).get(VIEW_URL).json()
    assert list(data) == SECTIONS


def test_rpt_05_view_contains_own_data(world: dict[str, Any]) -> None:
    ali: User = world["ali"]
    response = _client(ali).get(VIEW_URL)
    assert response.status_code == 200
    assert response["Cache-Control"] == "no-store"
    data = response.json()

    profile = data["profile"]
    assert profile["account"]["hemis_id"] == ali.hemis_id
    assert profile["account"]["full_name"] == "Aliyev Ali"
    assert profile["account"]["direction"] == ali.direction.name  # type: ignore[union-attr]
    assert profile["contacts"]["bio"] == "bio-ali"
    assert profile["contacts"]["email"] == "ali@example.com"
    assert profile["consents"]["items"][0]["policy_version"] == "2026-11-22"

    membership = data["membership"]
    assert membership["total"] == 1
    assert membership["items"][0]["section"] == "ML-01"
    assert membership["items"][0]["status"] == MembershipStatus.APPROVED

    scores = data["scores"]
    assert scores["score"] is not None
    assert scores["score"]["max"] == 100
    assert scores["final_grades"]["items"][0]["confirmed_score"] == "72.00"
    assert scores["quizzes"]["items"][0] == {
        "topic": "M01",
        "number": 1,
        "started_at": scores["quizzes"]["items"][0]["started_at"],
        "submitted_at": scores["quizzes"]["items"][0]["submitted_at"],
        "score": 7,
        "max_score": 10,
    }
    sub = scores["submissions"]["items"][0]
    assert sub["assignment"] == "A01"
    assert sub["final_score"] == "80.00"

    activity = data["activity"]
    assert set(activity) == {"sessions", "events", "lab_events"}
    assert activity["sessions"]["items"][0]["ip"] == "10.0.0.7"
    assert activity["sessions"]["items"][0]["online_seconds"] >= 1799
    assert activity["events"]["items"][0]["path"] == "/page-ali"
    assert activity["lab_events"]["items"][0]["kind"] == LabEventKind.PASTE

    certificates = data["certificates"]
    assert certificates["total"] == 1
    cert = certificates["items"][0]
    assert cert["number"] == Certificate.objects.get(student=ali).number
    assert (cert["course"], cert["score"], cert["revoked_at"]) == (
        world["section"].course.title,
        "95.00",
        None,
    )


def test_rpt_05_567_heavy_and_third_party_text_is_not_on_page(world: dict[str, Any]) -> None:
    """Kod, daftar, chat, o'qituvchi xabari va AI murojaati matni sahifaga chiqmaydi."""
    body = _client(world["ali"]).get(VIEW_URL).content.decode()
    for marker in (
        "print('code-ali')",
        "nb-ali",
        "chat-ali",
        "teacher-msg-ali",
        "question-ali",
        "answer-ali",
    ):
        assert marker not in body, marker


def test_rpt_05_other_student_data_never_leaks(world: dict[str, Any]) -> None:
    """IDOR: begona talabaning id'si so'rovda bo'lsa ham faqat o'z ma'lumoti qaytadi."""
    vali: User = world["vali"]
    response = _client(world["ali"]).get(VIEW_URL, {"user_id": vali.pk, "student_id": vali.pk})
    assert response.status_code == 200
    body = response.content.decode()
    vali_cert = Certificate.objects.get(student=vali).number
    for marker in ("vali", vali.hemis_id, "10.9.9.9", "Valiyev", vali_cert):
        assert marker not in body, marker


def test_rpt_05_internal_fields_are_excluded(world: dict[str, Any]) -> None:
    ali: User = world["ali"]
    body = _client(ali).get(VIEW_URL).content.decode()
    token = Certificate.objects.get(student=ali).token
    for secret in (ali.password, SESSION_HASH, HIDDEN_SECRET, "987654321", NOTE_SECRET, token):
        assert secret not in body, secret
    data = json.loads(body)
    assert "session_key_hash" not in data["activity"]["sessions"]["items"][0]
    sub = data["scores"]["submissions"]["items"][0]
    assert not {"seed", "result", "code"} & set(sub)


def test_rpt_05_view_lists_are_capped(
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


def test_rpt_05_student_without_group_and_instructor_get_own_data(world: dict[str, Any]) -> None:
    lonely = make_user(full_name="Yolg'iz Talaba")
    data = _client(lonely).get(VIEW_URL).json()
    assert data["scores"]["score"] is None
    assert data["membership"] == {"total": 0, "items": []}
    assert data["certificates"] == {"total": 0, "items": []}
    assert data["profile"]["contacts"] == {"bio": "", "email": "", "phone": "", "photo_url": None}

    instructor: User = world["section"].instructor
    data = _client(instructor).get(VIEW_URL).json()
    assert list(data) == SECTIONS
    assert data["profile"]["account"]["hemis_id"] == instructor.hemis_id
    assert data["membership"]["total"] == 0
    assert data["scores"]["score"] is None


def _queries(client: APIClient) -> int:
    with CaptureQueriesContext(connection) as ctx:
        assert client.get(VIEW_URL).status_code == 200
    return len(ctx.captured_queries)


def test_rpt_05_query_count_does_not_grow_with_rows(world: dict[str, Any]) -> None:
    """N+1 yo'q: yozuvlar ko'paysa ham so'rovlar soni o'zgarmaydi."""
    ali: User = world["ali"]
    section: Section = world["section"]
    client = _client(ali)
    before = _queries(client)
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
    cache.clear()
    assert _queries(client) == before


def test_rpt_05_response_matches_openapi(
    world: dict[str, Any],
    openapi: dict[str, Any],  # noqa: F811
) -> None:
    """NFR-08: javob `docs/openapi.yaml` sxemasiga aynan mos (frontend `schema.d.ts` dan)."""
    response = _client(world["ali"]).get(VIEW_URL)
    assert response.status_code == 200
    _check(openapi, VIEW_URL, json.loads(response.content))
