"""AGR-02, AGR-04, ADM-02 (#489): `manage.py regrade_submissions` — infratuzilma xatosidan keyin.

Docker ~30 s+ ishlamasa navbatdagi topshiriqlar `error/sandbox_unavailable` bo'ladi. Buyruq faqat
shu xato kodidagi va `--since` dan keyin tugagan yozuvlarni `queued` ga qaytaradi (`attempts=0`),
har biriga audit yozuvi, vazifa — commit'dan keyin. `--dry-run` hech narsani o'zgartirmaydi.
Ochiq urinishi bor talaba o'tkazib yuboriladi (bir vaqtda bitta ochiq urinish).
"""

from __future__ import annotations

from datetime import timedelta
from io import StringIO
from typing import Any

import pytest
from django.core.management import CommandError, call_command
from django.utils import timezone

from apps.audit.models import Action, AuditLog
from apps.grading import service
from apps.grading.models import (
    Assignment,
    Level,
    StudentAssignment,
    Submission,
    SubmissionStatus,
    Variant,
)
from tests.accounts.factories import make_user
from tests.sections.factories import make_course

pytestmark = pytest.mark.django_db


@pytest.fixture
def record() -> StudentAssignment:
    assignment = Assignment.objects.create(
        course=make_course(), code="A01", title="A01", topic_code="M01", statement="s"
    )
    variant = Variant.objects.create(assignment=assignment, level=Level.BASIC, number=1, params={})
    return StudentAssignment.objects.create(
        student=make_user(), assignment=assignment, variant=variant, level=Level.BASIC, seed=1
    )


def _error(record: StudentAssignment, error: str, minutes_ago: int, **extra: Any) -> Submission:
    finished = timezone.now() - timedelta(minutes=minutes_ago)
    return Submission.objects.create(
        student_assignment=record,
        code="x = 1",
        status=SubmissionStatus.ERROR,
        error=error,
        attempts=3,
        started_at=finished,
        finished_at=finished,
        **extra,
    )


@pytest.fixture
def dispatched(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    calls: list[int] = []
    monkeypatch.setattr(service, "_dispatch", calls.append)
    return calls


def _run(*args: str) -> str:
    out = StringIO()
    call_command("regrade_submissions", *args, stdout=out)
    return out.getvalue()


def _since(minutes_ago: int) -> str:
    return (timezone.now() - timedelta(minutes=minutes_ago)).isoformat()


def test_agr_02_regrade_requeues_only_matching_errors_since(
    record: StudentAssignment, dispatched: list[int], django_capture_on_commit_callbacks: Any
) -> None:
    target = _error(record, "sandbox_unavailable", 10)
    other_record = StudentAssignment.objects.create(
        student=make_user(),
        assignment=record.assignment,
        variant=record.variant,
        level=Level.BASIC,
        seed=2,
    )
    old = _error(other_record, "sandbox_unavailable", 600)
    lost = _error(other_record, "worker_lost", 5)

    with django_capture_on_commit_callbacks(execute=True):
        out = _run("--error", "sandbox_unavailable", "--since", _since(60))

    assert "1" in out
    target.refresh_from_db()
    assert target.status == SubmissionStatus.QUEUED
    assert target.attempts == 0
    assert target.error == ""
    assert target.finished_at is None
    assert target.started_at is None
    assert target.requeued_at is not None
    assert dispatched == [target.pk]
    for untouched in (old, lost):
        untouched.refresh_from_db()
        assert untouched.status == SubmissionStatus.ERROR
    log = AuditLog.objects.get(action=Action.SUBMISSION_REGRADED)
    assert log.actor is None
    assert log.target_id == str(target.pk)
    assert log.before == {"status": "error", "error": "sandbox_unavailable", "attempts": 3}
    assert log.after == {"status": "queued"}


def test_agr_02_regrade_dry_run_changes_nothing(
    record: StudentAssignment, dispatched: list[int], django_capture_on_commit_callbacks: Any
) -> None:
    target = _error(record, "sandbox_unavailable", 10)
    with django_capture_on_commit_callbacks(execute=True):
        out = _run("--error", "sandbox_unavailable", "--since", _since(60), "--dry-run")
    assert str(target.pk) in out
    target.refresh_from_db()
    assert target.status == SubmissionStatus.ERROR
    assert dispatched == []
    assert not AuditLog.objects.filter(action=Action.SUBMISSION_REGRADED).exists()


def test_agr_02_regrade_skips_student_with_open_attempt(
    record: StudentAssignment, dispatched: list[int], django_capture_on_commit_callbacks: Any
) -> None:
    failed = _error(record, "sandbox_unavailable", 10)
    pending = Submission.objects.create(student_assignment=record, code="y = 2")
    with django_capture_on_commit_callbacks(execute=True):
        out = _run("--error", "sandbox_unavailable", "--since", _since(60))
    failed.refresh_from_db()
    assert failed.status == SubmissionStatus.ERROR
    assert dispatched == []
    assert "o'tkazib yuborildi: 1" in out
    pending.refresh_from_db()
    assert pending.status == SubmissionStatus.QUEUED


@pytest.mark.parametrize(
    "args",
    [
        ("--since", "kecha"),
        ("--error", "", "--since", "2026-12-01T00:00:00+05:00"),
        ("--since", "2026-12-01T00:00:00"),  # vaqt zonasisiz — noaniq
    ],
)
def test_agr_02_regrade_rejects_bad_arguments(args: tuple[str, ...]) -> None:
    with pytest.raises(CommandError):
        _run(*args)


def test_agr_02_regrade_since_is_required() -> None:
    with pytest.raises(CommandError):
        _run("--error", "sandbox_unavailable")
