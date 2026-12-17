"""GAM-04..07 (#578; ADR-0013 "Guruh reytingi"): guruh reytingi API va maxfiylik.

- `GET /api/sections/{id}/leaderboard?period=week|month|semester&around=me` — tartib, teng XP
  qoidasi (bir xil o'rin), ±5 oyna, nofaollar yashirin, `me` kartochkasi (o'rin, XP, farq, lab).
- IDOR: talaba faqat o'z guruhini, o'qituvchi faqat o'z guruhlarini ko'radi — aks holda 404.
- Maxfiylik: javobda faqat ism, XP va o'rin; yashiringan talaba boshqalarga ko'rinmaydi, o'zi
  ko'radi. `GET/PATCH /api/me/gamification`.
- So'rovlar soni guruh hajmiga bog'liq emas; davrlar Asia/Tashkent bo'yicha.
"""

from __future__ import annotations

import itertools
import json
from collections.abc import Iterator
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from django.core.cache import cache
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.courses.models import Topic
from apps.gamification import leaderboard, service
from apps.gamification.models import GamificationSettings, XpEvent, XpKind
from apps.grading.models import Assignment, Level, Variant
from apps.sections.models import AccessWindow, MembershipStatus, Section, WindowMode
from tests.accounts.factories import make_user
from tests.sections.factories import make_instructor, make_membership, make_section

pytestmark = pytest.mark.django_db

TASHKENT = ZoneInfo("Asia/Tashkent")
_source = itertools.count(1)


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


def _member(section: Section, name: str) -> User:
    student = make_user(full_name=name)
    make_membership(section=section, student=student, status=MembershipStatus.APPROVED)
    return student


def _xp(student: User, amount: int, day: date | None = None) -> None:
    XpEvent.objects.create(
        student=student,
        kind=XpKind.LECTURE_COMPLETED,
        source_id=next(_source),
        points=max(amount, 1),
        amount=amount,
        day=day or service.xp_day(timezone.now()),
    )


def _url(section: Section, **params: str) -> str:
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return f"/api/sections/{section.pk}/leaderboard" + (f"?{query}" if query else "")


@pytest.fixture
def group() -> dict[str, Any]:
    section = make_section(name="ML-01")
    people = {
        name: _member(section, name)
        for name in (
            "Aliyev Ali",
            "Boboyev Bobur",
            "Valiyev Vali",
            "G'aniyev G'ani",
            "Nofaol Nodir",
        )
    }
    _xp(people["Aliyev Ali"], 30)
    _xp(people["Valiyev Vali"], 20)  # teng XP — ism bo'yicha Bobur'dan keyin
    _xp(people["Boboyev Bobur"], 20)
    _xp(people["G'aniyev G'ani"], 10)
    _xp(people["Nofaol Nodir"], 0)  # chegara tufayli 0 — nofaol
    return {"section": section, **people}


# --- Tartib, teng XP, nofaollar (GAM-05, GAM-06) -------------------------------------------


def test_gam_05_order_ties_share_rank_and_inactive_hidden(group: dict[str, Any]) -> None:
    body = _client(group["section"].instructor).get(_url(group["section"])).json()
    assert [(r["rank"], r["name"], r["xp"]) for r in body["rows"]] == [
        (1, "Aliyev Ali", 30),
        (2, "Boboyev Bobur", 20),
        (2, "Valiyev Vali", 20),
        (4, "G'aniyev G'ani", 10),
    ]
    assert body["count"] == 4
    assert [r["name"] for r in body["top"]] == ["Aliyev Ali", "Boboyev Bobur", "Valiyev Vali"]
    assert body["me"] is None  # o'qituvchi uchun kartochka yo'q
    assert all(r["is_me"] is False for r in body["rows"])


def test_gam_05_period_filter_semester_includes_older_xp(group: dict[str, Any]) -> None:
    section = group["section"]
    Section.objects.filter(pk=section.pk).update(created_at=timezone.now() - timedelta(days=120))
    old = service.xp_day(timezone.now()) - timedelta(days=60)
    _xp(group["Nofaol Nodir"], 100, old)
    client = _client(section.instructor)
    week = client.get(_url(section, period="week")).json()
    assert "Nofaol Nodir" not in [r["name"] for r in week["rows"]]
    semester = client.get(_url(section, period="semester")).json()
    assert semester["rows"][0] == {"rank": 1, "name": "Nofaol Nodir", "xp": 100, "is_me": False}
    assert client.get(_url(section, period="year")).status_code == 400


def test_gam_05_period_bounds_follow_tashkent_calendar() -> None:
    section = make_section()
    created = datetime(2026, 9, 1, 2, 0, tzinfo=TASHKENT)  # UTC'da hali 31-avgust
    Section.objects.filter(pk=section.pk).update(created_at=created)
    section.refresh_from_db()
    thursday = date(2026, 12, 17)
    assert leaderboard.period_bounds("week", section, thursday) == (
        date(2026, 12, 14),
        date(2026, 12, 20),
    )
    assert leaderboard.period_bounds("month", section, thursday) == (
        date(2026, 12, 1),
        date(2026, 12, 31),
    )
    assert leaderboard.period_bounds("month", section, date(2027, 2, 10)) == (
        date(2027, 2, 1),
        date(2027, 2, 28),
    )
    assert leaderboard.period_bounds("semester", section, thursday) == (date(2026, 9, 1), thursday)
    with pytest.raises(ValueError, match="year"):
        leaderboard.period_bounds("year", section, thursday)


def test_gam_05_week_excludes_last_sunday_night_in_tashkent() -> None:
    section = make_section()
    a, b = _member(section, "A"), _member(section, "B")
    sunday_night = datetime(2026, 12, 13, 23, 30, tzinfo=TASHKENT)  # UTC 18:30, o'tgan hafta
    monday_early = datetime(2026, 12, 14, 0, 30, tzinfo=TASHKENT)  # UTC'da hali yakshanba
    _xp(a, 50, service.xp_day(sunday_night))
    _xp(b, 5, service.xp_day(monday_early))
    start, end = leaderboard.period_bounds("week", section, date(2026, 12, 17))
    rows = leaderboard.standings(section, start, end, None)
    assert [(r.name, r.xp) for r in rows] == [("B", 5)]


def test_gam_05_other_sections_and_pending_members_are_excluded(group: dict[str, Any]) -> None:
    other = make_section()
    _xp(_member(other, "Begona Guruh"), 999)
    pending = make_user(full_name="Kutayotgan")
    make_membership(section=group["section"], student=pending, status=MembershipStatus.PENDING)
    _xp(pending, 999)
    body = _client(group["section"].instructor).get(_url(group["section"])).json()
    assert {r["name"] for r in body["rows"]} == {
        "Aliyev Ali",
        "Boboyev Bobur",
        "Valiyev Vali",
        "G'aniyev G'ani",
    }


# --- "Sizning o'rningiz" va ±5 (GAM-04, GAM-05) ---------------------------------------------


def _lab_topic(section: Section, code: str, order: int, *, open_now: bool) -> Topic:
    topic = Topic.objects.create(
        course=section.course, code=code, title=f"Mavzu {code}", order=order
    )
    assignment = Assignment.objects.create(
        course=section.course, code=f"A{code[-2:]}", title="Lab", topic_code=code, statement="s"
    )
    Variant.objects.create(assignment=assignment, level=Level.BASIC, number=1, params={})
    AccessWindow.objects.create(
        section=section,
        topic=topic,
        mode=WindowMode.OPEN_NOW if open_now else WindowMode.CLOSED,
        opens_at=timezone.now() - timedelta(minutes=1) if open_now else None,
    )
    return topic


def test_gam_04_my_card_rank_gap_and_next_lab(group: dict[str, Any]) -> None:
    section = group["section"]
    _lab_topic(section, "M01", 1, open_now=False)  # yopiq oyna — o'tkaziladi
    _lab_topic(section, "M02", 2, open_now=True)
    body = _client(group["Valiyev Vali"]).get(_url(section)).json()
    assert body["me"] == {
        "rank": 2,
        "xp": 20,
        "gap_to_next": 10,
        "hidden": False,
        "next_lab": {"code": "M02", "title": "Mavzu M02"},
    }
    assert [r["name"] for r in body["rows"] if r["is_me"]] == ["Valiyev Vali"]
    leader = _client(group["Aliyev Ali"]).get(_url(section)).json()["me"]
    assert (leader["rank"], leader["gap_to_next"]) == (1, None)
    idle = _client(group["Nofaol Nodir"]).get(_url(section)).json()["me"]
    assert (idle["rank"], idle["xp"], idle["gap_to_next"]) == (None, 0, None)


def test_gam_04_around_me_is_plus_minus_five() -> None:
    section = make_section()
    students = [_member(section, f"Talaba {i:02d}") for i in range(15)]
    for i, student in enumerate(students):
        _xp(student, 150 - i * 10)  # 1-o'rin — Talaba 00
    me = students[7]  # 8-o'rin
    body = _client(me).get(_url(section, around="me")).json()
    assert [r["rank"] for r in body["rows"]] == list(range(3, 14))
    assert [r["rank"] for r in body["top"]] == [1, 2, 3]
    assert body["count"] == 15
    first = _client(students[0]).get(_url(section, around="me")).json()
    assert [r["rank"] for r in first["rows"]] == list(range(1, 7))
    outsider = _member(section, "Yangi")  # reytingda yo'q — oxirgi 5 ta
    tail = _client(outsider).get(_url(section, around="me")).json()
    assert [r["rank"] for r in tail["rows"]] == list(range(11, 16))
    assert _client(section.instructor).get(_url(section, around="me")).status_code == 400


# --- Maxfiylik (GAM-07) ---------------------------------------------------------------------


def test_gam_07_response_has_only_name_xp_and_rank(group: dict[str, Any]) -> None:
    response = _client(group["Aliyev Ali"]).get(_url(group["section"]))
    raw = json.dumps(response.json())
    for student in User.objects.filter(role=Role.STUDENT):
        assert student.hemis_id not in raw
        assert f'"id": {student.pk}' not in raw
    assert all(set(r) == {"rank", "name", "xp", "is_me"} for r in response.json()["rows"])


def test_gam_07_hidden_student_sees_self_but_others_do_not(group: dict[str, Any]) -> None:
    section, bobur = group["section"], group["Boboyev Bobur"]
    response = _client(bobur).patch(
        "/api/me/gamification", {"hide_from_leaderboard": True}, format="json"
    )
    assert response.json() == {"hide_from_leaderboard": True}
    own = _client(bobur).get(_url(section)).json()
    assert own["me"]["rank"] == 2
    assert own["me"]["hidden"] is True
    assert [r["name"] for r in own["rows"] if r["is_me"]] == ["Boboyev Bobur"]
    for viewer in (group["Aliyev Ali"], section.instructor):
        body = _client(viewer).get(_url(section)).json()
        assert [(r["rank"], r["name"]) for r in body["rows"]] == [
            (1, "Aliyev Ali"),
            (2, "Valiyev Vali"),
            (3, "G'aniyev G'ani"),
        ]
        assert "Boboyev Bobur" not in json.dumps(body)


def test_gam_07_settings_api_student_only() -> None:
    student = _member(make_section(), "A")
    client = _client(student)
    assert client.get("/api/me/gamification").json() == {"hide_from_leaderboard": False}
    assert not GamificationSettings.objects.exists()  # GET qator yaratmaydi
    assert client.patch("/api/me/gamification", {}, format="json").status_code == 200
    client.patch("/api/me/gamification", {"hide_from_leaderboard": True}, format="json")
    client.patch("/api/me/gamification", {"hide_from_leaderboard": False}, format="json")
    assert GamificationSettings.objects.get().hide_from_leaderboard is False
    bad = client.patch("/api/me/gamification", {"hide_from_leaderboard": "x"}, format="json")
    assert bad.status_code == 400
    assert _client(make_instructor()).get("/api/me/gamification").status_code == 403
    assert _client().patch("/api/me/gamification", {}).status_code in (401, 403)


# --- Ruxsatlar (IDOR) -----------------------------------------------------------------------


def test_gam_05_access_own_group_only(group: dict[str, Any]) -> None:
    section = group["section"]
    url = _url(section)
    assert _client(group["Aliyev Ali"]).get(url).status_code == 200
    assert _client(section.instructor).get(url).status_code == 200
    admin = make_user(role=Role.ADMIN, direction=None)
    assert _client(admin).get(url).status_code == 200
    stranger = _member(make_section(), "Begona")
    assert _client(stranger).get(url).status_code == 404
    pending = make_user()
    make_membership(section=section, student=pending, status=MembershipStatus.PENDING)
    assert _client(pending).get(url).status_code == 404
    assert _client(make_instructor()).get(url).status_code == 404
    assert _client().get(url).status_code in (401, 403)
    assert _client(section.instructor).get("/api/sections/999999/leaderboard").status_code == 404


def test_gam_05_query_count_does_not_depend_on_group_size(group: dict[str, Any]) -> None:
    section = group["section"]
    _lab_topic(section, "M01", 1, open_now=True)
    me = group["Aliyev Ali"]
    with CaptureQueriesContext(connection) as small:
        assert _client(me).get(_url(section)).status_code == 200
    for i in range(10):
        _xp(_member(section, f"Qo'shimcha {i}"), i + 1)
    GamificationSettings.objects.create(student=group["Valiyev Vali"], hide_from_leaderboard=True)
    with CaptureQueriesContext(connection) as large:
        assert _client(me).get(_url(section)).status_code == 200
    assert len(large) == len(small)


# --- Migratsiya -----------------------------------------------------------------------------


def _migrate_to_latest() -> None:
    executor = MigrationExecutor(connection)
    executor.migrate(executor.loader.graph.leaf_nodes())


@pytest.mark.django_db(transaction=True)
def test_gam_07_settings_migration_reversible() -> None:
    _migrate_to_latest()
    executor = MigrationExecutor(connection)
    executor.migrate([("gamification", "0003_badge")])
    assert "gamification_gamificationsettings" not in connection.introspection.table_names()
    executor.loader.build_graph()
    executor.migrate([("gamification", "0004_gamificationsettings")])
    assert "gamification_gamificationsettings" in connection.introspection.table_names()
    _migrate_to_latest()
