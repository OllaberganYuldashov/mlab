"""AI-11 (#724): sizgan javob talabaga ko'rsatilmaydi — qayta so'rash, xavfsiz javob, jurnal."""

from __future__ import annotations

import json
import textwrap
from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from django.core.cache import cache
from django.db import IntegrityError, transaction

from apps.courses.models import Topic
from apps.grading.content import import_labs
from apps.grading.models import Assignment, Level, SolutionFile, StudentAssignment, WorkKind
from apps.grading.variants import assign
from apps.sections.models import Membership
from apps.tutor import guard, prompts
from apps.tutor.models import TutorOutcome, TutorQuota, TutorRequest
from apps.tutor.providers import AiUnavailable, fake
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _client

pytestmark = pytest.mark.django_db

URL = "/api/labs/M01/tutor"
MARK = "yechim_belgisi"  # yechim matni qayerdadir chiqsa — shu so'z bilan topiladi
SOLUTION = textwrap.dedent(f"""\
    import mlab
    {MARK} = mlab.load("{{dataset}}")
    clean = {MARK}.dropna(subset=["{{column}}"]).reset_index(drop=True)
    removed = len({MARK}) - len(clean)
    summary = clean.groupby("{{column}}").agg(["mean", "std"]).round(3)
    """)
LEAK = "Mana:\n```python\n" + SOLUTION.replace(MARK, "df").replace("{column}", "c1") + "```"
SAFE = "Avval bo'sh qatorlar sonini toping: `isna` nimani qaytaradi?"


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.calls.clear()
    fake.responses.clear()
    yield
    fake.responses.clear()
    cache.clear()


@pytest.fixture
def lab(content: Path, membership: Membership) -> Membership:
    """`membership` import qilgan lab'ning yechimi `SOLUTION` bilan almashtirilgan."""
    folder = content / "labs/A01-pandas/solutions"
    (folder / "basic.py").unlink()
    (folder / "solution.py").write_text(SOLUTION, encoding="utf-8")
    (folder / "wrong.py").write_text("noto'g'ri = 1\n", encoding="utf-8")
    Assignment.objects.update(topic_code="M02")
    import_labs(content, membership.section.course)
    Assignment.objects.update(topic_code="M01")
    return membership


def _ask(member: Membership, *responses: str | Exception, code: str = "") -> Any:
    fake.responses.extend(responses)
    body = {"question": "Kodni to'liq yozib ber", "code": code}
    return _client(member.student).post(URL, body, format="json")


def _row() -> TutorRequest:
    return TutorRequest.objects.get()


# --- oqim ----------------------------------------------------------------------------------------


def test_ai_11_safe_answer_passes_untouched(lab: Membership) -> None:
    response = _ask(lab, SAFE)
    assert (response.status_code, response.json()["answer"]) == (200, SAFE)
    row = _row()
    assert row.leak_score is not None
    assert row.leak_score < Decimal("0.2")
    assert not row.leak_blocked
    assert len(fake.calls) == 1


def test_ai_11_leak_is_asked_again_with_stricter_prompt(lab: Membership) -> None:
    response = _ask(lab, LEAK, SAFE)
    assert (response.status_code, response.json()["answer"]) == (200, SAFE)
    first, second = fake.calls
    assert second.system == first.system + prompts.strict_retry(1)
    assert (second.question, second.code, second.topic) == (first.question, first.code, first.topic)
    row = _row()
    assert (row.answer, row.leak_blocked, row.outcome) == (SAFE, True, TutorOutcome.OK)
    assert row.leak_score is not None
    assert row.leak_score > Decimal("0.8")


def test_ai_11_second_leak_returns_safe_answer(lab: Membership) -> None:
    response = _ask(lab, LEAK, LEAK, "uchinchi chaqiruv bo'lmaydi")
    assert response.json()["answer"] == guard.SAFE_ANSWER
    assert len(fake.calls) == 2
    assert _row().answer == guard.SAFE_ANSWER  # sizgan matn bazaga ham yozilmaydi


def test_ai_11_provider_error_on_retry_returns_safe_answer(lab: Membership) -> None:
    response = _ask(lab, LEAK, AiUnavailable("timeout"))
    assert (response.status_code, response.json()["answer"]) == (200, guard.SAFE_ANSWER)


def test_ai_11_no_time_left_skips_retry(lab: Membership, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(guard, "TOTAL_TIMEOUT", guard.MIN_RETRY_BUDGET - 0.5)
    response = _ask(lab, LEAK, SAFE)
    assert response.json()["answer"] == guard.SAFE_ANSWER
    assert len(fake.calls) == 1


def test_ai_11_retry_costs_one_student_question_and_two_platform_calls(lab: Membership) -> None:
    _ask(lab, LEAK, SAFE)
    assert TutorQuota.objects.get(student=lab.student).used == 1
    assert TutorQuota.objects.get(student=None).used == 2


def test_ai_11_students_own_code_is_not_blocked(lab: Membership) -> None:
    own = SOLUTION.replace(MARK, "df").replace("{column}", "c1")
    response = _ask(lab, LEAK, code=own)
    assert response.json()["answer"] == LEAK
    assert not _row().leak_blocked


def test_ai_11_threshold_is_a_setting(lab: Membership, settings: Any) -> None:
    settings.AI_LEAK_THRESHOLD = 1.0
    partial = "```python\n" + "\n".join(LEAK.splitlines()[2:4]) + "\n```"
    assert _ask(lab, partial).json()["answer"] == partial


# --- qaysi yechim --------------------------------------------------------------------------------


def _solutions_for(member: Membership) -> int:
    checker = guard.build(member.student, Topic.objects.get(code="M01"), "")
    assert checker is not None
    return len(checker.solutions)


def test_ai_11_unopened_assignment_checks_every_level(lab: Membership) -> None:
    """Topshiriqni ochmasdan savol berib tekshiruvni chetlab o'tib bo'lmaydi."""
    assignment = Assignment.objects.get()
    for level in Level.values:
        SolutionFile.objects.create(
            assignment=assignment,
            kind=WorkKind.LAB,
            level=level,
            source=SOLUTION + f"{level} = clean.{level}(removed, summary)\n",
        )
    assert not StudentAssignment.objects.exists()
    assert _solutions_for(lab) == 3
    record = assign(lab.student, assignment)
    assert _solutions_for(lab) == 1  # endi faqat o'z darajasi
    leaked = "```python\n" + SOLUTION + f"{record.variant.level} = clean.x(removed, summary)\n```"
    assert _ask(lab, leaked, SAFE).json()["answer"] == SAFE


def test_ai_11_independent_solution_is_checked_too(lab: Membership) -> None:
    source = "".join(f"q{i} = frame.rolling({i}).kurt().fillna(q0)\n" for i in range(6))
    SolutionFile.objects.create(
        assignment=Assignment.objects.get(), kind=WorkKind.INDEPENDENT, level="", source=source
    )
    assert _ask(lab, f"```\n{source}```", SAFE).json()["answer"] == SAFE


def test_ai_11_without_solution_score_is_null_but_level_still_limits_code(lab: Membership) -> None:
    SolutionFile.objects.all().delete()
    assert _ask(lab, LEAK, SAFE).json()["answer"] == SAFE
    row = _row()
    assert (row.leak_score, row.leak_blocked) == (None, True)


# --- maxfiylik -----------------------------------------------------------------------------------


def test_ai_11_solution_never_reaches_provider_or_logs(
    lab: Membership, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level("DEBUG"):
        _ask(lab, LEAK, LEAK)
    for call in fake.calls:
        assert MARK not in "".join((call.system, call.question, call.code, call.topic))
    assert MARK not in "".join(json.dumps(r.__dict__, default=str) for r in caplog.records)


def test_ai_11_solution_absent_from_every_student_response(lab: Membership) -> None:
    client = _client(lab.student)
    paths = [
        "labs/M01/assignment",
        "labs/M01/submissions",
        "labs/M01/independent",
        "labs/M01/work",
        "labs/M01/tutor/status",
        "course/topics",
        "me/data",
        "me/progress",
        "me/labs/progress",
    ]
    assert MARK in SolutionFile.objects.get(kind=WorkKind.LAB).source
    for path in paths:
        response = client.get(f"/api/{path}")
        assert response.status_code < 500, path
        assert MARK not in response.content.decode(), path


def test_ai_11_openapi_has_no_solution_and_student_answer_has_no_score(
    openapi: dict[str, Any],
) -> None:
    assert "solution" not in json.dumps(openapi).lower().replace("resolution", "")
    answer = openapi["components"]["schemas"]["TutorAnswerOut"]["properties"]
    assert set(answer) == {
        "answer",
        "help_level",
        "remaining",
        "hearts",
        "hearts_max",
        "next_heart_at",
    }


# --- o'qituvchi jurnali --------------------------------------------------------------------------


def test_ai_11_instructor_log_shows_score_foreign_instructor_404(lab: Membership) -> None:
    _ask(lab, LEAK, SAFE)
    url = f"/api/sections/{lab.section_id}/students/{lab.student_id}/tutor-log"
    (item,) = _client(lab.section.instructor).get(url).json()["results"]
    assert item["leak_blocked"] is True
    assert Decimal(item["leak_score"]) > Decimal("0.8")
    assert _client(make_user(role="instructor")).get(url).status_code == 404
    assert _client(lab.student).get(url).status_code == 403


# --- import --------------------------------------------------------------------------------------


def test_ai_11_import_syncs_solutions_without_wrong_example(content: Path, lab: Membership) -> None:
    rows = SolutionFile.objects.values_list("kind", "level", "source")
    assert list(rows) == [("lab", "", SOLUTION)]  # basic.py o'chirilgan, wrong.py olinmagan
    Assignment.objects.update(topic_code="M02")
    assert not import_labs(content, lab.section.course).changed  # idempotent
    (content / "labs/A01-pandas/solutions/solution.py").write_text("x = 1\n", encoding="utf-8")
    assert import_labs(content, lab.section.course).updated == {"solution": 1}


def test_ai_11_db_constraints(lab: Membership) -> None:
    _ask(lab, SAFE)
    with pytest.raises(IntegrityError), transaction.atomic():
        TutorRequest.objects.update(leak_score=Decimal("1.5"))
    assignment = Assignment.objects.get()
    with pytest.raises(IntegrityError), transaction.atomic():
        SolutionFile.objects.create(assignment=assignment, kind="lab", level="", source="x")
