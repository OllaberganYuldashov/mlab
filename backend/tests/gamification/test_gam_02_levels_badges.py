"""GAM-02, GAM-03 (#577; ADR-0013 "Darajalar va nishonlar"): XP dan daraja va ML unvoni, nishonlar.

- Daraja — jami XP dan sof funksiya (`rules.level_for`); chegarada almashadi.
- Nishon — bir marta (UNIQUE), shart bajarilmasa berilmaydi; preview (AGR-10) nishon bermaydi.
- `GET /api/me/xp` — `level`, `title`, `level_xp`, `next_level_xp`, `badges`; o'qituvchi talaba
  kartasida (RPT-06) ko'radi. `backfill_xp` nishonlarni asl vaqti bilan beradi.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime, timedelta
from io import StringIO
from zoneinfo import ZoneInfo

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

from apps.courses.models import LectureProgress
from apps.gamification import rules, service
from apps.gamification.models import Badge
from apps.gamification.rules import BadgeCode
from apps.grading import service as grading
from apps.grading.models import Assignment, Submission, SubmissionPolicy, WorkKind
from apps.grading.sandbox import fake
from apps.sections.models import Membership
from tests.accounts.factories import make_user
from tests.gamification.test_gam_01_xp import (
    _done,
    _half,
    _quiz_topic,
    _record,
    _solve,
    _topics,
)
from tests.grading.test_agr_02_submit_api import _post, membership  # noqa: F401
from tests.grading.test_agr_07_assignment_import import content  # noqa: F401  (fixture)
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_instructor

pytestmark = pytest.mark.django_db

ME = "/api/me/xp"
TASHKENT = ZoneInfo("Asia/Tashkent")


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.responses.clear()
    fake.calls.clear()
    yield
    cache.clear()


def _badges(student_id: int) -> list[str]:
    return sorted(Badge.objects.filter(student_id=student_id).values_list("code", flat=True))


# --- Darajalar (GAM-02) ---------------------------------------------------------------------


def test_gam_02_level_table_is_monotonic_and_uses_srs_titles() -> None:
    thresholds = [level.min_xp for level in rules.LEVELS]
    assert thresholds[0] == 0
    assert thresholds == sorted(set(thresholds))  # qat'iy o'sadi
    titles = list(dict.fromkeys(level.title for level in rules.LEVELS))
    assert titles == ["Data Explorer", "Junior ML Engineer", "ML Engineer", "ML Researcher"]
    assert [level.number for level in rules.LEVELS] == list(range(1, len(rules.LEVELS) + 1))


@pytest.mark.parametrize(
    ("total", "number", "title", "level_xp", "next_xp"),
    [
        (0, 1, "Data Explorer", 0, 50),
        (49, 1, "Data Explorer", 0, 50),
        (50, 2, "Data Explorer", 50, 120),
        (199, 3, "Data Explorer", 120, 200),
        (200, 4, "Junior ML Engineer", 200, 300),
        (559, 6, "Junior ML Engineer", 420, 560),
        (560, 7, "ML Engineer", 560, 720),
        (1100, 10, "ML Researcher", 1100, 1350),
        (1600, 12, "ML Researcher", 1600, None),
        (99999, 12, "ML Researcher", 1600, None),
    ],
)
def test_gam_02_level_changes_exactly_at_threshold(
    total: int, number: int, title: str, level_xp: int, next_xp: int | None
) -> None:
    level = rules.level_for(total)
    assert (level.number, level.title, level.min_xp, level.next_xp) == (
        number,
        title,
        level_xp,
        next_xp,
    )


def test_gam_02_negative_total_is_rejected() -> None:
    with pytest.raises(ValueError, match="XP"):
        rules.level_for(-1)


def test_gam_02_level_from_ledger_crosses_threshold() -> None:
    student = make_user()
    topics = _topics(5)
    at = timezone.now()
    for topic in topics[:4]:
        service.award_lecture(student.pk, topic.pk, at)  # 40
    assert service.profile(student.pk).level.number == 1
    service.award_lecture(student.pk, topics[4].pk, at)  # 50
    profile = service.profile(student.pk)
    assert (profile.xp.total, profile.level.number, profile.level.next_xp) == (50, 2, 120)


# --- Nishonlar (GAM-03) ---------------------------------------------------------------------


def test_gam_03_badge_codes_have_name_and_condition() -> None:
    assert set(rules.BADGE_CONDITIONS) == set(BadgeCode.values)
    for code in BadgeCode:
        assert str(code.label)
        assert str(rules.BADGE_CONDITIONS[code.value])


def test_gam_03_first_lab_and_perfect_lab(membership: Membership) -> None:  # noqa: F811
    student = membership.student.pk
    fake.responses.append(_half())
    grading.grade(_post(membership).json()["id"])  # 40 ball
    assert _badges(student) == [BadgeCode.FIRST_LAB]
    awarded = Badge.objects.get(student_id=student).awarded_at
    best = _post(membership).json()["id"]
    grading.grade(best)  # 100 ball
    grading.grade(best)  # takroriy yetkazish — nishon takrorlanmaydi
    assert _badges(student) == [BadgeCode.FIRST_LAB, BadgeCode.PERFECT_LAB]
    assert Badge.objects.get(student_id=student, code=BadgeCode.FIRST_LAB).awarded_at == awarded


def test_gam_03_practice_lab_gives_no_badge(membership: Membership) -> None:  # noqa: F811
    sid = _post(membership).json()["id"]
    Submission.objects.filter(pk=sid).update(policy=SubmissionPolicy.PRACTICE)
    grading.grade(sid)
    assert _badges(membership.student.pk) == []


def test_gam_03_lab_preview_gives_no_badge(membership: Membership) -> None:  # noqa: F811
    instructor = membership.section.instructor
    url = f"/api/sections/{membership.section_id}/preview/labs/M01/submissions"
    sid = _client(instructor).post(url, {"code": "df = 1"}, format="json").json()["id"]
    grading.grade(sid)  # 100 ball, lekin ko'rib chiqish
    assert not Badge.objects.exists()


def test_gam_03_perfect_quiz_only_at_100_percent() -> None:
    member = _approved()
    _quiz_topic(member)
    _solve(member, correct=9)
    assert _badges(member.student.pk) == []
    _solve(member, correct=10)
    assert _badges(member.student.pk) == [BadgeCode.PERFECT_QUIZ]


def test_gam_03_quiz_preview_gives_no_badge() -> None:
    member = _approved()
    _quiz_topic(member)
    client = _client(member.section.instructor)
    base = f"/api/sections/{member.section_id}/preview"
    attempt = client.post(f"{base}/topics/M01/quiz/attempts").json()["id"]
    client.post(f"{base}/quiz/attempts/{attempt}/submit", {"answers": {}}, format="json")
    assert not Badge.objects.exists()


def test_gam_03_five_lectures_once() -> None:
    student = make_user()
    topics = _topics(6)
    at = timezone.now()
    for topic in topics[:4]:
        service.award_lecture(student.pk, topic.pk, at)
    assert _badges(student.pk) == []
    service.award_lecture(student.pk, topics[4].pk, at)
    service.award_lecture(student.pk, topics[5].pk, at)
    service.award_lecture(student.pk, topics[4].pk, at)  # takror
    assert Badge.objects.filter(student=student, code=BadgeCode.FIVE_LECTURES).count() == 1


def test_gam_03_first_independent(membership: Membership) -> None:  # noqa: F811
    record = _record(membership.student, Assignment.objects.get())
    sub = _done(record, "30", kind=WorkKind.INDEPENDENT)
    service.award_submission(sub.pk, timezone.now())
    assert _badges(membership.student.pk) == [BadgeCode.FIRST_INDEPENDENT]


def test_gam_03_streak_needs_three_consecutive_tashkent_weeks() -> None:
    student = make_user()
    topics = _topics(5)
    # 2026-12-07 — dushanba. Yakshanba 23:30 Toshkent (UTC'da hali yakshanba 18:30) — o'sha hafta.
    week1 = datetime(2026, 12, 13, 23, 30, tzinfo=TASHKENT)
    week2 = datetime(2026, 12, 14, 0, 30, tzinfo=TASHKENT)  # UTC'da 13-dekabr, Toshkentda dushanba
    week4 = datetime(2026, 12, 28, 10, 0, tzinfo=TASHKENT)
    service.award_lecture(student.pk, topics[0].pk, week1)
    service.award_lecture(student.pk, topics[1].pk, week2)
    service.award_lecture(student.pk, topics[2].pk, week4)  # 3-hafta o'tkazib yuborilgan
    assert _badges(student.pk) == []
    week5 = week4 + timedelta(days=7)
    week6 = week5 + timedelta(days=7)
    service.award_lecture(student.pk, topics[3].pk, week5)
    assert _badges(student.pk) == []
    service.award_lecture(student.pk, topics[4].pk, week6)  # 5-ma'ruza ham — `five_lectures`
    badge = Badge.objects.get(student=student, code=BadgeCode.STREAK_3_WEEKS)
    assert badge.awarded_at == week6


def test_gam_03_streak_counts_week_crossing_utc_boundary() -> None:
    student = make_user()
    topics = _topics(3)
    sunday = datetime(2026, 12, 13, 23, 30, tzinfo=TASHKENT)  # 1-hafta
    for i, topic in enumerate(topics):
        service.award_lecture(student.pk, topic.pk, sunday + timedelta(hours=1, days=7 * i))
    # 1 soatdan keyin — Toshkentda dushanba: 14, 21, 28-dekabr haftalari ketma-ket.
    assert _badges(student.pk) == [BadgeCode.STREAK_3_WEEKS]


def test_gam_03_badge_is_unique_in_database() -> None:
    student = make_user()
    Badge.objects.create(student=student, code=BadgeCode.FIRST_LAB, awarded_at=timezone.now())
    with pytest.raises(IntegrityError), transaction.atomic():
        Badge.objects.create(student=student, code=BadgeCode.FIRST_LAB, awarded_at=timezone.now())
    with pytest.raises(IntegrityError), transaction.atomic():
        Badge.objects.create(student=student, code="bogus", awarded_at=timezone.now())


# --- API ------------------------------------------------------------------------------------


def test_gam_02_me_xp_has_level_title_and_badges() -> None:
    member = _approved()
    topics = _topics(5)
    at = timezone.now()
    for topic in topics:
        service.award_lecture(member.student.pk, topic.pk, at)
    other = make_user()  # begona nishon aralashmaydi
    Badge.objects.create(student=other, code=BadgeCode.FIRST_LAB, awarded_at=at)
    body = _client(member.student).get(ME).json()
    assert {k: body[k] for k in ("total", "level", "title", "level_xp", "next_level_xp")} == {
        "total": 50,
        "level": 2,
        "title": "Data Explorer",
        "level_xp": 50,
        "next_level_xp": 120,
    }
    badges = {b["code"]: b for b in body["badges"]}
    assert list(badges) == list(BadgeCode.values)  # hammasi, belgilangan tartibda
    assert badges[BadgeCode.FIVE_LECTURES]["awarded_at"] is not None
    assert badges[BadgeCode.FIRST_LAB]["awarded_at"] is None
    assert all(b["name"] and b["condition"] for b in body["badges"])


def test_gam_02_me_xp_still_student_only() -> None:
    assert _client(make_instructor()).get(ME).status_code == 403


def test_gam_02_openapi_describes_xp_on_me_and_card() -> None:
    from drf_spectacular.generators import SchemaGenerator

    generator = SchemaGenerator()  # type: ignore[no-untyped-call]
    schema = generator.get_schema(request=None, public=True)  # type: ignore[no-untyped-call]
    schemas = schema["components"]["schemas"]
    assert {"level", "title", "level_xp", "next_level_xp", "badges"} <= set(
        schemas["MyXp"]["properties"]
    )
    assert schemas["StudentCard"]["properties"]["xp"]["$ref"].endswith("/MyXp")


# --- Talaba kartasi (RPT-06) ----------------------------------------------------------------


def test_gam_02_instructor_sees_xp_on_student_card() -> None:
    member = _approved()
    for topic in _topics(5):
        service.award_lecture(member.student.pk, topic.pk, timezone.now())
    url = f"/api/sections/{member.section_id}/students/{member.student_id}/card"
    xp = _client(member.section.instructor).get(url).json()["xp"]
    assert (xp["total"], xp["level"], xp["title"]) == (50, 2, "Data Explorer")
    assert [b["code"] for b in xp["badges"] if b["awarded_at"]] == [BadgeCode.FIVE_LECTURES]
    assert _client(make_instructor()).get(url).status_code == 404  # begona o'qituvchi


# --- backfill va migratsiya -----------------------------------------------------------------


def test_gam_03_backfill_awards_badges_with_original_time() -> None:
    student = make_user()
    topics = _topics(5)
    past = timezone.now() - timedelta(days=30)
    for i, topic in enumerate(topics):
        LectureProgress.objects.create(
            student=student, topic=topic, max_step=1, completed_at=past + timedelta(minutes=i)
        )
    call_command("backfill_xp", stdout=StringIO())
    badge = Badge.objects.get(student=student)
    assert (badge.code, badge.awarded_at) == (BadgeCode.FIVE_LECTURES, past + timedelta(minutes=4))
    call_command("backfill_xp", stdout=StringIO())
    assert Badge.objects.count() == 1


def _migrate_to_latest() -> None:
    executor = MigrationExecutor(connection)
    executor.migrate(executor.loader.graph.leaf_nodes())


@pytest.mark.django_db(transaction=True)
def test_gam_03_badge_migration_reversible() -> None:
    _migrate_to_latest()
    executor = MigrationExecutor(connection)
    executor.migrate([("gamification", "0002_append_only_trigger")])
    assert "gamification_badge" not in connection.introspection.table_names()
    executor.loader.build_graph()
    executor.migrate([("gamification", "0003_badge")])
    assert "gamification_badge" in connection.introspection.table_names()
    _migrate_to_latest()
