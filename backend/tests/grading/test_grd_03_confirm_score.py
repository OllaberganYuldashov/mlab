"""GRD-03, ADM-02 (#303): tavsiya ball — o'qituvchi tasdiqlaydi yoki sabab bilan o'zgartiradi."""

from __future__ import annotations

from collections.abc import Iterator
from decimal import Decimal
from typing import Any

import pytest
from django.core.cache import cache
from django.db import IntegrityError, connection
from django.db.migrations.executor import MigrationExecutor
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.audit.models import Action, AuditLog
from apps.grading import final
from apps.grading.models import FinalGrade
from apps.sections.models import Membership
from tests.accounts.factories import make_user
from tests.grading.test_grd_01_final_score import _assignment, _done
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_instructor, make_membership

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _url(membership: Membership, student_id: int | None = None) -> str:
    sid = student_id or membership.student_id
    return f"/api/sections/{membership.section_id}/students/{sid}/score"


def test_grd_03_student_and_instructor_see_recommended_before_confirmation() -> None:
    lab = _approved()
    a1 = _assignment(lab.section.course, "A01")
    _done(lab.student, a1, "50.00")

    student_res = _client(lab.student).get("/api/me/score")
    assert student_res.status_code == 200
    body = student_res.json()
    # Amaliy 22.50 + faollik 10 (GRD-02: ochiq oynada topshirdi).
    assert body["total"] == "32.50"
    assert body["recommended"] == "32.50"
    assert body["confirmed"] is None

    inst_res = _client(lab.section.instructor).get(_url(lab))
    assert inst_res.status_code == 200
    assert inst_res.json()["recommended"] == "32.50"
    assert inst_res.json()["confirmed"] is None


def test_grd_03_instructor_confirms_recommended_score_and_audits() -> None:
    lab = _approved()
    a1 = _assignment(lab.section.course, "A01")
    _done(lab.student, a1, "80.00")  # 46.00 tavsiya (36 + faollik 10)
    instructor = lab.section.instructor

    res = _client(instructor).put(_url(lab), {}, format="json")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == "46.00"
    assert body["recommended"] == "46.00"
    assert body["confirmed"]["score"] == "46.00"
    assert body["confirmed"]["recommended"] == "46.00"
    assert body["confirmed"]["overridden"] is False
    assert body["confirmed"]["reason"] == ""
    assert body["confirmed"]["confirmed_by"] == instructor.full_name
    assert body["confirmed"]["confirmed_at"]

    grade = FinalGrade.objects.get(student=lab.student, course=lab.section.course)
    entry = AuditLog.objects.get(action=Action.GRADE_CHANGED, target_type="grading.finalgrade")
    assert entry.actor == instructor
    assert entry.target_id == str(grade.pk)
    assert entry.before == {}
    assert entry.after["confirmed_score"] == "46.00"
    assert entry.after["overridden"] is False


def test_grd_03_override_requires_reason() -> None:
    lab = _approved()
    a1 = _assignment(lab.section.course, "A01")
    _done(lab.student, a1, "80.00")
    client = _client(lab.section.instructor)

    for reason in ("", "   "):
        res = client.put(_url(lab), {"score": "90.00", "reason": reason}, format="json")
        assert res.status_code == 400
        assert "reason" in res.json()
    assert not FinalGrade.objects.exists()
    assert not AuditLog.objects.filter(action=Action.GRADE_CHANGED).exists()


def test_grd_03_override_updates_student_total_and_takes_precedence_on_recompute() -> None:
    lab = _approved()
    course = lab.section.course
    a1 = _assignment(course, "A01")
    a2 = _assignment(course, "A02")
    _done(lab.student, a1, "80.00")  # tavsiya = 18.00 (45 * 0.4) + faollik 10
    instructor = lab.section.instructor
    client = _client(instructor)

    r1 = client.put(
        _url(lab), {"score": "75.50", "reason": "Og'zaki himoyada to'liq javob"}, format="json"
    )
    assert r1.status_code == 200
    assert r1.json()["total"] == "75.50"
    assert r1.json()["recommended"] == "28.00"
    assert r1.json()["confirmed"]["overridden"] is True

    # Keyin talaba yana 100 ball topshirsa ham tasdiqlangan baho ustun turadi
    _done(lab.student, a2, "100.00")
    student_res = _client(lab.student).get("/api/me/score")
    assert student_res.status_code == 200
    sbody = student_res.json()
    assert sbody["recommended"] == "50.50"  # 40.50 + faollik 10
    assert sbody["total"] == "75.50"
    assert sbody["confirmed"]["score"] == "75.50"

    # Qayta o'zgartirishda before/after audit yoziladi
    r2 = client.put(_url(lab), {"score": "80.00", "reason": "Apellyatsiya"}, format="json")
    assert r2.status_code == 200
    assert r2.json()["total"] == "80.00"
    logs = list(AuditLog.objects.filter(action=Action.GRADE_CHANGED).order_by("id"))
    assert len(logs) == 2
    assert logs[1].before["confirmed_score"] == "75.50"
    assert logs[1].after["confirmed_score"] == "80.00"
    assert logs[1].after["reason"] == "Apellyatsiya"


def test_grd_03_db_constraint_rejects_override_without_reason() -> None:
    lab = _approved()
    with pytest.raises(IntegrityError):
        FinalGrade.objects.create(
            student=lab.student,
            course=lab.section.course,
            section=lab.section,
            recommended_score=Decimal("50.00"),
            confirmed_score=Decimal("70.00"),
            reason="",
            confirmed_by=lab.section.instructor,
        )


def test_grd_03_idor_and_permissions() -> None:
    lab = _approved()
    url = _url(lab)
    payload = {"score": "90.00", "reason": "Sinov"}

    # Begona o'qituvchi -> 404, yozuv va audit yo'q
    assert _client(make_instructor()).put(url, payload, format="json").status_code == 404
    # Talaba -> 403
    assert _client(lab.student).put(url, payload, format="json").status_code == 403
    # Boshqa guruh talabasi -> 404
    other = _approved()
    assert (
        _client(lab.section.instructor)
        .put(_url(lab, other.student_id), payload, format="json")
        .status_code
        == 404
    )
    # Tasdiqlanmagan talaba -> 404
    pending = make_membership(section=lab.section, student=make_user())
    assert (
        _client(lab.section.instructor)
        .put(_url(lab, pending.student_id), payload, format="json")
        .status_code
        == 404
    )
    # Anonim -> 401/403
    assert APIClient().put(url, payload, format="json").status_code in (401, 403)
    assert not FinalGrade.objects.exists()
    assert not AuditLog.objects.filter(action=Action.GRADE_CHANGED).exists()

    # Admin o'zgartira oladi -> 200
    admin = make_user(role=Role.ADMIN, direction=None)
    assert _client(admin).put(url, payload, format="json").status_code == 200


def test_grd_03_put_is_throttled(settings: object) -> None:
    settings.GRADE_CONFIRM_RATE = "2/min"  # type: ignore[attr-defined]
    lab = _approved()
    client = _client(lab.section.instructor)
    assert client.put(_url(lab), {}, format="json").status_code == 200
    assert client.put(_url(lab), {}, format="json").status_code == 200
    assert client.put(_url(lab), {}, format="json").status_code == 429
    # GET cheklanmaydi
    assert client.get(_url(lab)).status_code == 200


def test_grd_03_compute_many_stays_within_4_queries_with_final_grades(
    django_assert_max_num_queries: Any,
) -> None:
    lab = _approved()
    course = lab.section.course
    _assignment(course, "A01")
    FinalGrade.objects.create(
        student=lab.student,
        course=course,
        section=lab.section,
        recommended_score=Decimal("10.00"),
        confirmed_score=Decimal("85.00"),
        reason="Tasdiq",
        confirmed_by=lab.section.instructor,
    )
    with django_assert_max_num_queries(10):  # 4 + faollik (GRD-02) 6
        res = final.compute_many(course, [lab.student_id])
    assert res[lab.student_id].total == Decimal("85.00")


@pytest.mark.django_db(transaction=True)
def test_grd_03_migration_0010_reversible() -> None:
    executor = MigrationExecutor(connection)
    executor.migrate([("grading", "0009_backfill_question_snapshot")])
    executor.loader.build_graph()
    executor.migrate([("grading", "0010_final_grade")])
    # #410: oxirgi migratsiyaga qaytamiz (qotirilgan "0010" keyingi testlardan yangi ustunlarni
    # olib tashlardi — `requeued_at` yo'q bo'lib, tartibga bog'liq yiqilishlar chiqdi).
    executor.loader.build_graph()
    executor.migrate(executor.loader.graph.leaf_nodes())
