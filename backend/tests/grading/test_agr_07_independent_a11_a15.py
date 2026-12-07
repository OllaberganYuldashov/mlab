"""AGR-07, AGR-05 (#382): A11-A15 mustaqil topshiriqlari va yashirin test himoyasi."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from apps.courses.models import Topic
from apps.grading.content import LabData, import_labs, load_labs
from apps.grading.models import Assignment, AssignmentStep, TestFile, TestKind, WorkKind
from apps.grading.views_student import render_statement
from tests.labs.test_lab_05_autosave import _approved, _client

CONTENT = Path(__file__).resolve().parents[3] / "content"
TARGET_CODES = ("A11", "A12", "A13", "A14", "A15")
_LOAD_RE = re.compile(r'mlab\.load\(\s*["\']([^"\']+)["\']\s*\)')


@pytest.fixture(scope="module")
def target_labs() -> dict[str, LabData]:
    return {lab.code: lab for lab in load_labs(CONTENT) if lab.code in TARGET_CODES}


def test_agr_07_a11_to_a15_have_complete_independent_tasks(
    target_labs: dict[str, LabData],
) -> None:
    assert tuple(sorted(target_labs)) == TARGET_CODES
    for code in TARGET_CODES:
        lab = target_labs[code]
        assert lab.independent.strip(), f"{code}: mustaqil topshiriq sharti bo'sh"
        assert len(lab.independent_steps) == 3, f"{code}: 3 ta mustaqil qadam bo'lishi kerak"
        assert sum(step.points for step in lab.independent_steps) == 100, code
        for step in lab.independent_steps:
            assert step.visible is not None, f"{code}/{step.key}: visible yo'q"
            assert step.visible.strip(), f"{code}/{step.key}: visible bo'sh"
            assert step.hidden.strip(), f"{code}/{step.key}: hidden yo'q"


def test_agr_07_a11_to_a15_solutions_and_wrong_compile_for_all_variants(
    target_labs: dict[str, LabData],
) -> None:
    available_datasets = {p.stem for p in (CONTENT / "datasets").glob("*.csv")}
    for code in TARGET_CODES:
        lab = target_labs[code]
        lab_dir = next((CONTENT / "labs").glob(f"{code}-*"))
        sol_dir = lab_dir / "independent" / "solutions"
        sol_path = sol_dir / "solution.py"
        wrong_path = sol_dir / "wrong.py"
        assert sol_path.is_file(), f"{code}: independent/solutions/solution.py yo'q"
        assert wrong_path.is_file(), f"{code}: independent/solutions/wrong.py yo'q"

        sol_tpl = sol_path.read_text(encoding="utf-8")
        wrong_tpl = wrong_path.read_text(encoding="utf-8")
        for level, number, params in lab.variants:
            for label, tpl in (("solution", sol_tpl), ("wrong", wrong_tpl)):
                rendered = render_statement(tpl, params)
                compile(rendered, f"{code}/{level}-{number}/{label}.py", "exec")
                for ds in _LOAD_RE.findall(rendered):
                    assert ds in available_datasets, f"{code}/{label}: noma'lum dataset {ds!r}"

        for step in lab.independent_steps:
            for ds in _LOAD_RE.findall(step.hidden):
                assert ds in available_datasets, f"{code}/{step.key}: noma'lum dataset {ds!r}"


@pytest.mark.django_db
def test_agr_05_a11_to_a15_independent_import_and_hidden_tests_not_leaked(
    target_labs: dict[str, LabData],
) -> None:
    membership = _approved(open_window=False)
    course = membership.section.course
    for lab in load_labs(CONTENT):
        Topic.objects.get_or_create(
            course=course,
            code=lab.topic,
            defaults={"title": lab.topic, "order": int(lab.topic[1:])},
        )

    import_labs(CONTENT, course)
    # Qayta import idempotent
    assert not import_labs(CONTENT, course).changed

    student = _client(membership.student)
    for code in TARGET_CODES:
        lab = target_labs[code]
        assignment = Assignment.objects.get(course=course, code=code)
        ind_steps = AssignmentStep.objects.filter(assignment=assignment, kind=WorkKind.INDEPENDENT)
        assert ind_steps.count() == 3
        assert TestFile.objects.filter(step__in=ind_steps, kind=TestKind.VISIBLE).count() == 3
        assert TestFile.objects.filter(step__in=ind_steps, kind=TestKind.HIDDEN).count() == 3

        # AGR-05: API yashirin test nomi va manbasini talabaga yubormaydi
        resp = student.get(f"/api/labs/{lab.topic}/independent")
        assert resp.status_code == 200, (code, resp.status_code)
        body = resp.json()
        assert body["code"] == code
        assert len(body["steps"]) == 3
        assert all(s["visible_test"] for s in body["steps"])
        serialized = str(body)
        for step in lab.independent_steps:
            tree = ast.parse(step.hidden)
            for node in tree.body:
                if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                    assert node.name not in serialized, (
                        f"{code}: yashirin test {node.name} API javobiga sizib chiqdi"
                    )
