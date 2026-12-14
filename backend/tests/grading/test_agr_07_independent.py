"""AGR-07, ACC-10, GRD-01 (#376): mustaqil topshiriq - import, avtobaholash va yakuniy ball."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from django.core.cache import cache
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.courses.content import ContentError
from apps.courses.models import Topic
from apps.grading import final, service
from apps.grading.content import import_labs, load_labs
from apps.grading.models import (
    Assignment,
    AssignmentStep,
    StudentAssignment,
    Submission,
    SubmissionPolicy,
    SubmissionStatus,
    TestFile,
    Understanding,
    WorkKind,
)
from apps.grading.sandbox import fake
from apps.grading.solutions import check_labs
from apps.sections.models import IndependentDeadline, Membership, Section
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_instructor, make_membership

pytestmark = pytest.mark.django_db

ASSIGNMENT = """code: A01
title: Mustaqil sinov
topic: M01
statement: |
  Asosiy shart: `{n}`.
steps:
  - key: calc
    title: Hisoblash
    points: 100
"""

TASK_YAML = """statement: |
  Mustaqil shart: `{n}` uchun `ind` ni hisoblang.
steps:
  - key: prep
    title: Tayyorlash
    points: 40
  - key: model
    title: Model
    points: 60
"""


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.responses.clear()
    fake.calls.clear()
    yield
    cache.clear()


@pytest.fixture
def ind_content(tmp_path: Path) -> Path:
    root = tmp_path / "content"
    lab = "labs/A01-sinov"
    _write(root, f"{lab}/assignment.yaml", ASSIGNMENT)
    for level in ("basic", "medium", "advanced"):
        for n in range(1, 6):
            _write(root, f"{lab}/variants/{level}-{n}.yaml", f"params:\n  n: {n}\n")
    _write(root, f"{lab}/tests/visible/calc.py", "def test_v(ns, params):\n    assert 'x' in ns\n")
    _write(
        root,
        f"{lab}/tests/hidden/calc.py",
        "def test_h(ns, params):\n    assert ns['x'] == params['n']\n",
    )
    _write(root, f"{lab}/solutions/solution.py", "x = {n}\n")

    # Mustaqil topshiriq qismi
    _write(root, f"{lab}/independent/task.yaml", TASK_YAML)
    _write(
        root,
        f"{lab}/independent/tests/visible/prep.py",
        "def test_ind_prep_v(ns, params):\n    assert 'a' in ns\n",
    )
    _write(
        root,
        f"{lab}/independent/tests/hidden/prep.py",
        "def test_ind_prep_h(ns, params):\n    assert ns['a'] == params['n']\n",
    )
    _write(
        root,
        f"{lab}/independent/tests/hidden/model.py",
        "def test_ind_model_h(ns, params):\n    assert ns['ind'] == params['n'] * 10\n",
    )
    _write(root, f"{lab}/independent/solutions/solution.py", "a = {n}\nind = {n} * 10\n")
    (root / "datasets").mkdir(exist_ok=True)
    return root


def _setup_membership(content: Path, *, open_window: bool = True) -> Membership:
    membership = _approved(open_window=open_window)
    Topic.objects.get_or_create(
        course=membership.section.course, code="M01", defaults={"title": "M1", "order": 1}
    )
    import_labs(content, membership.section.course)
    return membership


def test_agr_07_independent_import_and_validation(ind_content: Path) -> None:
    course = Section.objects.first()
    del course
    membership = _setup_membership(ind_content)
    a = Assignment.objects.get(course=membership.section.course, code="A01")
    assert "ind" in a.independent
    assert AssignmentStep.objects.filter(assignment=a, kind=WorkKind.LAB).count() == 1
    assert AssignmentStep.objects.filter(assignment=a, kind=WorkKind.INDEPENDENT).count() == 2
    assert TestFile.objects.filter(step__assignment=a, step__kind=WorkKind.INDEPENDENT).count() == 3

    # Idempotent qayta import
    assert not import_labs(ind_content, membership.section.course).changed

    # Yashirin test yo'q bo'lsa xato
    (ind_content / "labs/A01-sinov/independent/tests/hidden/model.py").unlink()
    with pytest.raises(ContentError, match=r"hidden/model\.py"):
        load_labs(ind_content)


def _inline_runner(payload: dict[str, Any]) -> dict[str, Any]:
    ns: dict[str, Any] = {}
    exec(compile(payload["code"], "<solution>", "exec"), ns)  # noqa: S102
    results: list[dict[str, Any]] = []
    for test in payload["tests"]:
        test_ns: dict[str, Any] = {}
        exec(compile(test["source"], "<test>", "exec"), test_ns)  # noqa: S102
        for name, fn in test_ns.items():
            if name.startswith("test_") and callable(fn):
                try:
                    fn(ns, payload["params"])
                    results.append(
                        {
                            "step": test["step"],
                            "kind": test["kind"],
                            "name": name,
                            "passed": True,
                            "message": "",
                            "ms": 1,
                        }
                    )
                except Exception as exc:
                    results.append(
                        {
                            "step": test["step"],
                            "kind": test["kind"],
                            "name": name,
                            "passed": False,
                            "message": str(exc) or "failed",
                            "ms": 1,
                        }
                    )
    return {"status": "ok", "tests": results}


def test_agr_07_independent_solutions_check(ind_content: Path) -> None:
    checked, failures = check_labs(ind_content, _inline_runner)
    assert checked == 15
    assert failures == []

    # Noto'g'ri mustaqil yechim xabar qilinadi
    _write(ind_content, "labs/A01-sinov/independent/solutions/solution.py", "a = {n}\nind = 0\n")
    _, failures = check_labs(ind_content, _inline_runner)
    assert failures
    assert any("ind" in str(f) or "model" in str(f) for f in failures)

    # Bo'sh kod bilan yashirin test o'tib ketishi ushlanadi
    _write(
        ind_content, "labs/A01-sinov/independent/solutions/solution.py", "a = {n}\nind = {n} * 10\n"
    )
    _write(
        ind_content,
        "labs/A01-sinov/independent/tests/hidden/model.py",
        "def test_ind_model_h(ns, params):\n    assert True\n",
    )
    _, leak_failures = check_labs(ind_content, _inline_runner)
    assert any("bo'sh kod" in str(f) for f in leak_failures)


def test_agr_07_independent_api_open_even_when_lab_closed_and_grade_flow(
    ind_content: Path,
) -> None:
    # Asosiy laboratoriya oynasi YOPIQ (ACC-01), lekin mustaqil topshiriq ochiq!
    membership = _setup_membership(ind_content, open_window=False)
    student = _client(membership.student)

    info = student.get("/api/labs/M01/independent")
    assert info.status_code == 200
    body = info.json()
    assert body["code"] == "A01"
    assert body["policy"] == "on_time"
    assert body["due_at"] is None
    assert [s["key"] for s in body["steps"]] == ["prep", "model"]
    assert body["steps"][0]["visible_test"] is not None
    assert body["steps"][1]["visible_test"] is None
    assert "test_ind_prep_h" not in str(body)
    assert "test_ind_model_h" not in str(body)

    # Mustaqil urinish va asosiy lab urinishi bir-biriga xalaqit bermaydi
    r_ind = student.post("/api/labs/M01/independent/submissions", {"code": "a = 1"}, format="json")
    assert r_ind.status_code == 202
    assert r_ind.json()["kind"] == WorkKind.INDEPENDENT
    sub_ind = Submission.objects.get(pk=r_ind.json()["id"])

    # Ikkinchi mustaqil urinish - 409
    assert (
        student.post(
            "/api/labs/M01/independent/submissions", {"code": "a = 2"}, format="json"
        ).status_code
        == 409
    )

    # Baholash sandbox navbatidan o'tadi; yashirin test nomi yashiriladi; savollar biriktirilmaydi
    fake.responses.append(
        {
            "status": "ok",
            "tests": [
                {
                    "step": "prep",
                    "kind": "visible",
                    "name": "test_ind_prep_v",
                    "passed": True,
                    "message": "",
                    "ms": 1,
                },
                {
                    "step": "prep",
                    "kind": "hidden",
                    "name": "secret_prep_name",
                    "passed": False,
                    "message": "secret_msg",
                    "ms": 1,
                },
                {
                    "step": "model",
                    "kind": "hidden",
                    "name": "secret_model_name",
                    "passed": True,
                    "message": "",
                    "ms": 1,
                },
            ],
        }
    )
    assert service.grade(sub_ind.pk) == "done"
    assert fake.calls[0]["params"] == StudentAssignment.objects.get().variant.params
    assert {t["step"] for t in fake.calls[0]["tests"]} == {"prep", "model"}

    sub_ind.refresh_from_db()
    assert sub_ind.score == 80  # 40 * 1/2 + 60 * 1/1
    assert sub_ind.final_score == Decimal("80.00")
    assert sub_ind.understanding == Understanding.NONE

    detail = student.get(f"/api/submissions/{sub_ind.pk}").json()
    assert "secret_prep_name" not in str(detail)
    assert "secret_msg" not in str(detail)
    assert detail["questions"] is None

    # Mustaqil urinishlar ro'yxati asosiy lab ro'yxatidan alohida
    ind_list = student.get("/api/labs/M01/independent/submissions").json()
    assert ind_list["best_final_score"] == "80.00"
    assert len(ind_list["submissions"]) == 1
    lab_list = student.get("/api/labs/M01/submissions").json()
    assert lab_list["best_final_score"] is None
    assert lab_list["submissions"] == []


def test_acc_10_independent_deadline_late_penalty_and_closed(ind_content: Path) -> None:
    membership = _setup_membership(ind_content, open_window=False)
    course = membership.section.course
    course.late_hours = 24
    course.late_penalty_percent = 20
    course.save()

    now = timezone.now()
    dl = IndependentDeadline.objects.create(
        section=membership.section, assignment="A01", due_at=now - timedelta(hours=2)
    )
    student = _client(membership.student)

    # Kechikkan oyna ichida: 20% jarima
    r_late = student.post("/api/labs/M01/independent/submissions", {"code": "x = 1"}, format="json")
    assert r_late.status_code == 202
    assert r_late.json()["policy"] == SubmissionPolicy.LATE
    sub = Submission.objects.get(pk=r_late.json()["id"])
    fake.responses.append(
        {
            "status": "ok",
            "tests": [
                {
                    "step": "prep",
                    "kind": "visible",
                    "name": "v",
                    "passed": True,
                    "message": "",
                    "ms": 1,
                },
                {
                    "step": "prep",
                    "kind": "hidden",
                    "name": "h",
                    "passed": True,
                    "message": "",
                    "ms": 1,
                },
                {
                    "step": "model",
                    "kind": "hidden",
                    "name": "h2",
                    "passed": True,
                    "message": "",
                    "ms": 1,
                },
            ],
        }
    )
    service.grade(sub.pk)
    sub.refresh_from_db()
    assert sub.score == 100
    assert sub.final_score == Decimal("80.00")

    # Muddat + kechikish oynasi tugagan -> 403 independent_closed
    dl.due_at = now - timedelta(hours=30)
    dl.save(update_fields=["due_at"])
    closed = student.post("/api/labs/M01/independent/submissions", {"code": "x = 2"}, format="json")
    assert (closed.status_code, closed.json()["code"]) == (403, "independent_closed")


def test_grd_01_final_score_includes_independent_within_4_queries(
    ind_content: Path, django_assert_max_num_queries: Any
) -> None:
    membership = _setup_membership(ind_content)
    course = membership.section.course
    a1 = Assignment.objects.get(course=course, code="A01")
    a2 = Assignment.objects.create(
        course=course, code="A02", title="A2", topic_code="M01", statement="s"
    )
    AssignmentStep.objects.create(
        assignment=a2, kind=WorkKind.INDEPENDENT, order=1, key="only", title="Ind", points=100
    )

    students = [membership.student, make_user()]
    variant = a1.variants.get(level="basic", number=1)
    sa1 = StudentAssignment.objects.create(
        student=students[0], assignment=a1, variant=variant, level="basic", seed=1
    )
    now = timezone.now()
    # Amaliy ball (kind=lab): 100; Mustaqil ball (kind=independent): A01=80, A02=0 -> o'rtacha 40%
    Submission.objects.create(
        student_assignment=sa1,
        kind=WorkKind.LAB,
        code="x",
        status=SubmissionStatus.DONE,
        score=100,
        final_score=Decimal("100.00"),
        result={"status": "ok", "tests": []},
        started_at=now,
        finished_at=now,
    )
    Submission.objects.create(
        student_assignment=sa1,
        kind=WorkKind.INDEPENDENT,
        code="ind",
        status=SubmissionStatus.DONE,
        score=80,
        final_score=Decimal("80.00"),
        result={"status": "ok", "tests": []},
        started_at=now,
        finished_at=now,
    )

    with django_assert_max_num_queries(10):  # 4 + faollik (GRD-02) 6
        scores = final.compute_many(course, [s.pk for s in students])

    comps = {c.key: c for c in scores[students[0].pk].components}
    assert comps["practical"].percent == Decimal("50.00")  # (100 + 0) / 2
    assert comps["practical"].points == Decimal("22.50")  # 45 * 50%
    assert comps["independent"].available is True
    assert comps["independent"].percent == Decimal("40.00")  # (80 + 0) / 2
    assert comps["independent"].points == Decimal("10.00")  # 25 * 40%
    assert scores[students[0].pk] == final.compute(students[0], course)


def test_agr_07_independent_idor(ind_content: Path) -> None:
    membership = _setup_membership(ind_content)
    other_student = _approved(open_window=True, course=membership.section.course).student
    r = _client(membership.student).post(
        "/api/labs/M01/independent/submissions", {"code": "a = 1"}, format="json"
    )
    sub_id = r.json()["id"]

    # Begona talaba o'zganing urinishini ko'ra olmaydi
    assert _client(other_student).get(f"/api/submissions/{sub_id}").status_code == 404
    assert _client(make_user()).get("/api/labs/M01/independent").status_code == 403

    url = (
        f"/api/sections/{membership.section_id}/labs/M01/students/"
        f"{membership.student_id}/independent/submissions"
    )
    assert _client(membership.section.instructor).get(url).status_code == 200
    assert _client(make_user(role=Role.ADMIN, direction=None)).get(url).status_code == 200
    assert _client(make_instructor()).get(url).status_code == 404
    assert _client(membership.student).get(url).status_code == 403
    assert APIClient().get(url).status_code in (401, 403)
    pending = make_membership(section=membership.section, student=make_user())
    pending_url = (
        f"/api/sections/{membership.section_id}/labs/M01/students/"
        f"{pending.student_id}/independent/submissions"
    )
    assert _client(membership.section.instructor).get(pending_url).status_code == 404


@pytest.mark.django_db(transaction=True)
def test_agr_07_independent_migration_is_reversible() -> None:
    executor = MigrationExecutor(connection)
    executor.migrate([("grading", "0011_submission_requeued_at")])
    executor.loader.build_graph()
    executor.migrate([("grading", "0012_independent_work_kind")])
    executor.loader.build_graph()
    executor.migrate([("grading", "0011_submission_requeued_at")])
    executor.loader.build_graph()
    executor.migrate([("grading", "0012_independent_work_kind")])
    # Keyingi transaction testlari uchun sxema to'liq holatga qaytadi (#563: grading.0013 ai_mode).
    executor.loader.build_graph()
    executor.migrate(executor.loader.graph.leaf_nodes())


def test_agr_07_491_fallback_code_requires_topic_in_course_acc_01(ind_content: Path) -> None:
    """#491 (egasining 2026-12-08 qarori A): ACC-01 saqlanadi.

    Mustaqil topshiriq oyna yopiq bo'lsa ham ochiq; zaxira yo'l (`A01` kodi) esa asosiy yo'l kabi
    mavzu talabaning kursida borligini tekshiradi.
    """
    membership = _setup_membership(ind_content, open_window=False)
    client = _client(membership.student)
    assert client.get("/api/labs/A01/independent").status_code == 200  # oyna yopiq — baribir ochiq

    Assignment.objects.filter(course=membership.section.course, code="A01").update(
        topic_code="M09"  # mavzusi kursda yo'q (import qilinmagan)
    )
    assert client.get("/api/labs/A01/independent").status_code == 404
    post = client.post("/api/labs/A01/independent/submissions", {"code": "a = 1"}, format="json")
    assert post.status_code == 404
    assert client.get("/api/labs/A01/independent/submissions").status_code == 404
    assert not Submission.objects.exists()
