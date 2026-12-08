"""AGR-02, AGR-04, AGR-06 (I3-06): Submission, baholash navbati, idempotentlik va qayta urinish.

Sandbox — `FakeSandbox` (talaba kodi testlarda ham hech qachon bajarilmaydi, AGR-03).
"""

from __future__ import annotations

import json
import secrets
import threading
from collections.abc import Iterator
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest
from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.courses.models import Topic
from apps.grading import service, tasks
from apps.grading.content import import_labs
from apps.grading.models import Assignment, StudentAssignment, Submission, SubmissionStatus
from apps.grading.sandbox import (
    LauncherSandbox,
    SandboxBusy,
    SandboxUnavailable,
    fake,
    get_sandbox,
)
from apps.grading.variants import assign
from apps.grading.views_student import MAX_CODE
from tests.grading.test_agr_07_assignment_import import content  # noqa: F401  (fixture)
from tests.labs.test_lab_05_autosave import _approved
from tests.test_nfr_16_settings_fail_fast import DEV_ENV, STRONG_KEY, run_django

pytestmark = pytest.mark.django_db

TOKEN = secrets.token_urlsafe(32)  # #490: soxta launcher tokeni
LAUNCHER_MAX_INPUT = 2_000_000  # bayt: sandbox/launcher.py MAX_INPUT (runner bilan bir xil)
HIDDEN_LOAD = "def test_shape(ns, params):\n    assert ns['df'].shape[0] > 0\n"


@pytest.fixture(autouse=True)
def _fresh_fake() -> Iterator[None]:
    fake.responses.clear()
    fake.calls.clear()
    yield
    fake.responses.clear()
    fake.calls.clear()


@pytest.fixture
def record(content: Path) -> StudentAssignment:  # noqa: F811
    membership = _approved()
    Topic.objects.create(course=membership.section.course, code="M02", title="T2", order=2)
    import_labs(content, membership.section.course)
    return assign(membership.student, Assignment.objects.get())


def _other(record: StudentAssignment) -> StudentAssignment:
    """Boshqa talabaning shu topshiriqdagi yozuvi (bir talabada bir vaqtda bitta ochiq urinish)."""
    return assign(_approved().student, record.assignment)


def _submit(record: StudentAssignment, code: str = "df = 1") -> Submission:
    dispatched: list[int] = []
    submission = service.enqueue(record, code, dispatch=dispatched.append)
    return submission


def _result(*tests: tuple[str, str, bool], status: str = "ok") -> dict[str, Any]:
    return {
        "status": status,
        "error": None,
        "stdout": "",
        "tests": [
            {"step": step, "kind": kind, "name": "t", "passed": passed, "message": "", "ms": 1}
            for step, kind, passed in tests
        ],
    }


def test_agr_06_each_attempt_is_a_record_and_dispatch_waits_for_commit(
    record: StudentAssignment, django_capture_on_commit_callbacks: Any
) -> None:
    dispatched: list[int] = []
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        first = service.enqueue(record, "a = 1", dispatch=dispatched.append)
        # AGR-02: bir vaqtda bitta ochiq urinish.
        with pytest.raises(service.SubmissionPending):
            service.enqueue(record, "a = 2", dispatch=dispatched.append)
        assert dispatched == []  # commit'dan oldin navbatga qo'yilmaydi
    for callback in callbacks:
        callback()
    assert dispatched == [first.pk]
    assert service.queue_depth() == {"queued": 1, "running": 0}
    service.grade(first.pk)
    second = service.enqueue(record, "a = 2", dispatch=dispatched.append)
    assert [s.status for s in Submission.objects.order_by("pk")] == ["done", "queued"]
    assert second.pk != first.pk


def test_agr_02_grade_sends_all_tests_and_params_and_stores_score(
    record: StudentAssignment,
) -> None:
    submission = _submit(record)
    assert service.grade(submission.pk) == "done"
    submission.refresh_from_db()
    assert (submission.status, submission.score, submission.attempts) == ("done", 100, 1)
    assert submission.finished_at is not None
    assert submission.started_at is not None
    (payload,) = fake.calls
    assert payload["code"] == "df = 1"
    assert payload["params"] == record.variant.params
    assert payload["time_limit"] == service.TIME_LIMIT
    # Yashirin testlar sandbox'ga boradi (faqat shu yerda), ko'rinadigan ham.
    kinds = sorted((t["step"], t["kind"]) for t in payload["tests"])
    assert kinds == [("clean", "hidden"), ("load", "hidden"), ("load", "visible")]
    assert HIDDEN_LOAD in [t["source"] for t in payload["tests"]]


def test_agr_05_score_is_points_times_passed_share_per_step(record: StudentAssignment) -> None:
    # load (40): 2 testdan 1 o'tdi → 20; clean (60): 3 dan 2 → 40. Jami 60, butun son.
    fake.responses.append(
        _result(
            ("load", "visible", True),
            ("load", "hidden", False),
            ("clean", "hidden", True),
            ("clean", "hidden", True),
            ("clean", "hidden", False),
        )
    )
    submission = _submit(record)
    service.grade(submission.pk)
    submission.refresh_from_db()
    assert submission.score == 60
    assert submission.result is not None
    assert len(submission.result["tests"]) == 5


def test_agr_05_compute_score_edges() -> None:
    steps = [("a", 33), ("b", 67)]
    assert service.compute_score(_result(("a", "hidden", True)), steps) == 33  # b — natija yo'q
    third = _result(("b", "hidden", True), ("b", "hidden", False), ("b", "hidden", False))
    assert service.compute_score(third, steps) == 22  # 67 // 3
    assert service.compute_score(_result(), steps) == 0


def test_agr_02_code_error_is_a_result_not_a_retry(record: StudentAssignment) -> None:
    fake.responses.append(
        _result(
            ("load", "visible", False),
            ("load", "hidden", False),
            ("clean", "hidden", False),
            status="code_error",
        )
    )
    submission = _submit(record)
    assert service.grade(submission.pk) == "done"
    submission.refresh_from_db()
    assert (submission.status, submission.score, submission.attempts) == ("done", 0, 1)


def test_agr_04_duplicate_delivery_grades_once(record: StudentAssignment) -> None:
    submission = _submit(record)
    assert service.grade(submission.pk) == "done"
    assert service.grade(submission.pk) == "skipped"
    assert service.grade(999_999) == "skipped"
    assert len(fake.calls) == 1
    submission.refresh_from_db()
    assert submission.attempts == 1


def test_agr_04_infra_error_retries_then_error(record: StudentAssignment) -> None:
    fake.responses.extend(SandboxUnavailable("down") for _ in range(service.MAX_ATTEMPTS))
    submission = _submit(record)
    for attempt in range(1, service.MAX_ATTEMPTS):
        with pytest.raises(service.RetryLater):
            service.grade(submission.pk)
        submission.refresh_from_db()
        assert (submission.status, submission.attempts) == ("queued", attempt)
    assert service.grade(submission.pk) == "error"
    submission.refresh_from_db()
    assert (submission.status, submission.error) == ("error", "sandbox_unavailable")
    assert submission.score is None
    assert submission.finished_at is not None
    assert len(fake.calls) == service.MAX_ATTEMPTS


def test_agr_04_infra_error_then_success(record: StudentAssignment) -> None:
    fake.responses.append(SandboxUnavailable("down"))
    submission = _submit(record)
    with pytest.raises(service.RetryLater):
        service.grade(submission.pk)
    assert service.grade(submission.pk) == "done"
    submission.refresh_from_db()
    assert (submission.status, submission.score, submission.attempts) == ("done", 100, 2)


@pytest.mark.parametrize(
    "response",
    [
        {"status": "bad_input", "error": "tests"},
        {"status": "ok", "tests": "yo'q"},
        {"status": "ok", "tests": [{"step": "load", "kind": "hidden", "passed": "ha"}]},
        # #204: so'rovda yo'q (step, kind) — soxta qator; yetishmayotgan test fayli
        {"status": "ok", "tests": [{"step": "x", "kind": "hidden", "passed": True}]},
        {"status": "ok", "tests": [{"step": "load", "kind": "hidden", "passed": True}]},
        {"status": "ok", "tests": []},
        {"status": "ok", "tests": [{"step": "load", "kind": "hidden", "passed": True, "ms": 1.5}]},
        {"status": "ok", "tests": [{"step": "load", "kind": "hidden", "passed": True, "name": 1}]},
        {
            "status": "ok",
            "tests": [{"step": "load", "kind": "visible", "passed": True}] * 501,
        },
    ],
)
def test_agr_04_bad_runner_result_is_error_without_retry(
    record: StudentAssignment, response: dict[str, Any]
) -> None:
    fake.responses.append(response)
    submission = _submit(record)
    assert service.grade(submission.pk) == "error"
    submission.refresh_from_db()
    assert (submission.status, submission.error, submission.attempts) == ("error", "bad_result", 1)


def test_agr_04_stale_running_is_reclaimed_fresh_running_is_not(
    record: StudentAssignment,
) -> None:
    submission = _submit(record)
    Submission.objects.filter(pk=submission.pk).update(
        status=SubmissionStatus.RUNNING, started_at=timezone.now(), attempts=1
    )
    assert service.grade(submission.pk) == "skipped"  # boshqa worker hali ishlayapti
    Submission.objects.filter(pk=submission.pk).update(
        started_at=timezone.now() - service.STALE_RUNNING - timedelta(seconds=1)
    )
    assert service.grade(submission.pk) == "done"  # worker o'lgan — qayta egallandi
    submission.refresh_from_db()
    assert submission.attempts == 2


def test_agr_04_late_finish_of_reclaimed_attempt_is_ignored(record: StudentAssignment) -> None:
    submission = _submit(record)
    claimed = service._claim(submission.pk)
    assert claimed is not None
    # Boshqa worker shu orada qayta egalladi (attempts oshdi): eski urinish natijasi yozilmaydi.
    Submission.objects.filter(pk=submission.pk).update(attempts=claimed.attempts + 1)
    assert service._finish(claimed, status=SubmissionStatus.DONE, score=5, result={}) is False
    submission.refresh_from_db()
    assert (submission.status, submission.score) == ("running", None)


def test_agr_04_requeue_stale_dispatches_only_stuck(record: StudentAssignment) -> None:
    old = timezone.now() - timedelta(minutes=10)
    done = _submit(record)
    Submission.objects.filter(pk=done.pk).update(created_at=old)
    service.grade(done.pk)
    stuck_queued = _submit(_other(record))
    Submission.objects.filter(pk=stuck_queued.pk).update(created_at=old)
    fresh = _submit(_other(record))
    stuck_running = _submit(_other(record))
    Submission.objects.filter(pk=stuck_running.pk).update(
        status=SubmissionStatus.RUNNING, started_at=old, attempts=1
    )
    dispatched: list[int] = []
    assert service.requeue_stale(dispatch=dispatched.append) == 2
    assert sorted(dispatched) == sorted([stuck_queued.pk, stuck_running.pk])
    assert fresh.pk not in dispatched
    # #410: qayta yuborilganlar belgilanadi — keyingi daqiqada yana yuborilmaydi.
    assert service.requeue_stale(dispatch=dispatched.append) == 0
    Submission.objects.update(requeued_at=timezone.now() - service.REQUEUE_INTERVAL)
    assert service.requeue_stale(dispatch=dispatched.append, limit=1) == 1


def test_agr_03_410_requeue_is_bounded_while_queue_is_long(record: StudentAssignment) -> None:
    """#410: navbat tabiiy uzaygan (30 talaba, concurrency=2) — har daqiqada qayta yuborilmaydi."""
    submission = _submit(record)
    start = timezone.now()
    dispatched: list[int] = []
    for minute in range(3, 13):  # 3-12 daqiqa: sweeper har daqiqada ishlaydi
        now = start + timedelta(minutes=minute)
        Submission.objects.filter(pk=submission.pk).update(created_at=start)
        service.requeue_stale(dispatch=dispatched.append, now=now)
    # 10 daqiqada ko'pi bilan 1 + 1 marta (REQUEUE_INTERVAL = 10 min), har daqiqada 10 emas.
    assert dispatched.count(submission.pk) <= 2
    assert dispatched.count(submission.pk) >= 1


def test_agr_03_410_retry_later_marks_requeue_so_sweeper_waits(record: StudentAssignment) -> None:
    """Celery retry (countdown) kutayotgan yozuvni sweeper darhol qayta yubormaydi."""
    fake.responses.append(SandboxUnavailable("down"))
    submission = _submit(record)
    Submission.objects.filter(pk=submission.pk).update(
        created_at=timezone.now() - timedelta(minutes=5)
    )
    with pytest.raises(service.RetryLater):
        service.grade(submission.pk)
    dispatched: list[int] = []
    assert service.requeue_stale(dispatch=dispatched.append) == 0


def test_agr_04_487_worker_lost_after_retry_is_requeued_without_10_min_wait(
    record: StudentAssignment,
) -> None:
    """#487: retry → qayta egallash → worker o'ldi. Sweeper `STALE_RUNNING` dan keyin yuboradi."""
    fake.responses.append(SandboxUnavailable("down"))
    submission = _submit(record)
    with pytest.raises(service.RetryLater):
        service.grade(submission.pk)
    claimed = service._claim(submission.pk)  # Celery retry egalladi, keyin worker OOM bilan o'ldi
    assert claimed is not None
    assert claimed.requeued_at is None
    later = timezone.now() + service.STALE_RUNNING + timedelta(minutes=1)
    dispatched: list[int] = []
    assert service.requeue_stale(dispatch=dispatched.append, now=later) == 1
    assert dispatched == [submission.pk]


def test_agr_04_488_busy_does_not_count_as_attempt(record: StudentAssignment) -> None:
    fake.responses.append(SandboxBusy("busy"))
    submission = _submit(record)
    with pytest.raises(service.RetryLater) as raised:
        service.grade(submission.pk)
    assert raised.value.busy is True
    submission.refresh_from_db()
    assert (submission.status, submission.attempts) == ("queued", 0)
    assert submission.requeued_at is not None  # Celery retry kutilmoqda — sweeper yubormaydi


def test_agr_04_488_long_busy_counts_after_grace(record: StudentAssignment) -> None:
    """Cheksiz emas: `BUSY_GRACE` dan keyin busy ham urinish — oxiri `sandbox_unavailable`."""
    submission = _submit(record)
    Submission.objects.filter(pk=submission.pk).update(
        created_at=timezone.now() - service.BUSY_GRACE - timedelta(seconds=1)
    )
    fake.responses.append(SandboxBusy("busy"))
    with pytest.raises(service.RetryLater) as raised:
        service.grade(submission.pk)
    assert raised.value.busy is False
    submission.refresh_from_db()
    assert submission.attempts == 1


def test_agr_04_488_celery_busy_retries_beyond_max_attempts(record: StudentAssignment) -> None:
    for _ in range(service.MAX_ATTEMPTS + 2):
        fake.responses.append(SandboxBusy("busy"))
    submission = _submit(record)
    assert tasks.grade_submission.apply(args=(submission.pk,)).get() == "done"
    submission.refresh_from_db()
    assert (submission.status, submission.attempts) == ("done", 1)


def test_agr_03_410_reclaim_stops_at_max_attempts(record: StudentAssignment) -> None:
    """Worker OOM/SIGKILL bilan o'lsa ham urinish cheksiz takrorlanmaydi: MAX_ATTEMPTS — error."""
    submission = _submit(record)
    old = timezone.now() - service.STALE_RUNNING - timedelta(seconds=1)
    Submission.objects.filter(pk=submission.pk).update(
        status=SubmissionStatus.RUNNING, started_at=old, attempts=service.MAX_ATTEMPTS
    )
    assert service.grade(submission.pk) == "error"
    submission.refresh_from_db()
    assert (submission.status, submission.error) == ("error", "worker_lost")
    assert submission.attempts == service.MAX_ATTEMPTS
    assert submission.finished_at is not None
    assert fake.calls == []  # sandbox qayta chaqirilmadi


def test_agr_03_410_sweeper_fails_exhausted_running_without_dispatch(
    record: StudentAssignment,
) -> None:
    exhausted = _submit(record)
    retryable = _submit(_other(record))
    old = timezone.now() - service.STALE_RUNNING - timedelta(seconds=1)
    Submission.objects.filter(pk=exhausted.pk).update(
        status=SubmissionStatus.RUNNING, started_at=old, attempts=service.MAX_ATTEMPTS
    )
    Submission.objects.filter(pk=retryable.pk).update(
        status=SubmissionStatus.RUNNING, started_at=old, attempts=service.MAX_ATTEMPTS - 1
    )
    dispatched: list[int] = []
    assert service.requeue_stale(dispatch=dispatched.append) == 1
    assert dispatched == [retryable.pk]
    exhausted.refresh_from_db()
    assert (exhausted.status, exhausted.error) == ("error", "worker_lost")
    # Qayta egallangan urinish ham chegaraga yetadi — keyin baholanadi yoki error, cheksiz emas.
    assert service.grade(retryable.pk) == "done"


def test_agr_03_410_timeouts_are_consistent() -> None:
    """Launcher eng ko'pi bilan RESPONSE_BUDGET da javob beradi; worker undan uzoq kutadi,
    Celery undan uzoq, "osilgan running" chegarasi esa Celery'dan uzoq — cheksiz sikl
    `SandboxUnavailable` (3 marta qayta) emas, `code_error` (0 ball) bo'ladi."""
    from apps.grading import sandbox as client
    from tests.sandbox.test_agr_03_launcher import launcher_mod

    assert launcher_mod.RESPONSE_BUDGET >= launcher_mod.WALL_TIMEOUT
    assert client.LAUNCHER_TIMEOUT > launcher_mod.RESPONSE_BUDGET
    assert settings.CELERY_TASK_SOFT_TIME_LIMIT > client.LAUNCHER_TIMEOUT
    assert settings.CELERY_TASK_TIME_LIMIT > settings.CELERY_TASK_SOFT_TIME_LIMIT
    assert service.STALE_RUNNING.total_seconds() > settings.CELERY_TASK_TIME_LIMIT


def test_agr_04_schema_rejects_inconsistent_states(record: StudentAssignment) -> None:
    submission = _submit(record)
    for values in (
        {"status": "done"},  # ball va natijasiz
        {"status": "error", "finished_at": timezone.now()},  # sababsiz
        {"status": "running"},  # boshlanish vaqtisiz
        {"score": 101},
    ):
        with pytest.raises(IntegrityError), transaction.atomic():
            Submission.objects.filter(pk=submission.pk).update(**values)


def test_agr_04_celery_task_runs_grade_and_retries_on_infra_error(
    record: StudentAssignment,
) -> None:
    fake.responses.append(SandboxUnavailable("down"))
    submission = _submit(record)
    # Eager: retry shu jarayonda darhol qayta bajariladi.
    outcome = tasks.grade_submission.apply(args=(submission.pk,))
    assert outcome.get() == "done"
    submission.refresh_from_db()
    assert (submission.status, submission.attempts) == ("done", 2)
    assert tasks.requeue_stale_submissions.apply().get() == 0


def test_agr_04_backoff_grows_with_jitter_and_cap() -> None:
    assert 5 <= tasks.backoff(0) <= 10
    assert 20 <= tasks.backoff(2) <= 25
    assert 60 <= tasks.backoff(10) <= 65


def test_agr_04_celery_settings() -> None:
    assert settings.CELERY_WORKER_CONCURRENCY == 2
    assert settings.CELERY_TASK_ACKS_LATE is True
    assert settings.CELERY_TASK_REJECT_ON_WORKER_LOST is True
    assert settings.CELERY_WORKER_PREFETCH_MULTIPLIER == 1
    assert tasks.grade_submission.acks_late is True


# --- LauncherSandbox: haqiqiy HTTP (lokal server), Docker'siz ---


class _Handler(BaseHTTPRequestHandler):
    reply: bytes = b"{}"
    status_code = 200
    received: list[dict[str, Any]] = []  # noqa: RUF012
    lengths: list[int] = []  # noqa: RUF012
    auth: list[str | None] = []  # noqa: RUF012

    def do_POST(self) -> None:
        type(self).auth.append(self.headers.get("Authorization"))
        length = int(self.headers["Content-Length"])
        type(self).lengths.append(length)
        type(self).received.append(json.loads(self.rfile.read(length)))
        self.send_response(self.status_code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(self.reply)

    def log_message(self, *_args: Any) -> None:
        return


@pytest.fixture
def launcher() -> Iterator[str]:
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    _Handler.received, _Handler.lengths, _Handler.auth = [], [], []
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def test_agr_04_launcher_posts_payload_and_parses_result(launcher: str) -> None:
    _Handler.reply, _Handler.status_code = json.dumps(_result(("a", "hidden", True))).encode(), 200
    assert LauncherSandbox(launcher + "/", TOKEN).run({"code": "x", "tests": []})["status"] == "ok"
    assert _Handler.received == [{"code": "x", "tests": []}]
    assert _Handler.auth == [f"Bearer {TOKEN}"]  # #490


@pytest.mark.parametrize("token", ["", "   "])
def test_agr_03_490_launcher_without_token_fails_before_request(launcher: str, token: str) -> None:
    with pytest.raises(SandboxUnavailable, match="SANDBOX_LAUNCHER_TOKEN"):
        LauncherSandbox(launcher, token).run({"code": "x", "tests": []})
    assert _Handler.received == []  # so'rov yuborilmadi


def test_agr_03_490_launcher_401_is_infra_error(launcher: str) -> None:
    _Handler.reply, _Handler.status_code = b'{"error": "unauthorized"}', 401
    with pytest.raises(SandboxUnavailable, match="401") as raised:
        LauncherSandbox(launcher, TOKEN).run({})
    assert not isinstance(raised.value, SandboxBusy)


def test_agr_03_490_get_sandbox_passes_token_from_settings() -> None:
    settings.SANDBOX_BACKEND = "launcher"
    settings.SANDBOX_LAUNCHER_URL = "http://sandbox-launcher:8080"
    settings.SANDBOX_LAUNCHER_TOKEN = TOKEN
    try:
        sandbox = get_sandbox()
    finally:
        settings.SANDBOX_BACKEND = "fake"
    assert isinstance(sandbox, LauncherSandbox)
    assert sandbox.token == TOKEN


def test_agr_03_167_max_code_fits_launcher_input_limit(launcher: str) -> None:
    """#167 (I3 security-review): 200k belgilik kod (emoji ham) launcher'ning 2 MB ichida.

    `\\uXXXX` qochirish bilan 200k emoji ≈ 2,4 MB bo'lardi — launcher 413, worker 3 marta
    qayta urinib, topshiriq `sandbox_unavailable` bilan tugardi. Endi UTF-8 (≈ 800 KB).
    """
    _Handler.reply, _Handler.status_code = json.dumps(_result(("a", "hidden", True))).encode(), 200
    code = "\U0001f600" * MAX_CODE
    LauncherSandbox(launcher, TOKEN).run({"code": code, "tests": []})
    assert _Handler.received[0]["code"] == code
    assert _Handler.lengths[0] < LAUNCHER_MAX_INPUT // 2
    lone = "x = '\ud800'"  # juftsiz surrogat: JSON'da ruxsat, UTF-8'da yo'q — yiqilmasin
    LauncherSandbox(launcher, TOKEN).run({"code": lone, "tests": []})
    assert _Handler.received[1]["code"] == lone


@pytest.mark.parametrize(
    ("reply", "status_code"),
    [(b"not json", 200), (b"[]", 200), (b'{"x": 1}', 500), (b" " * 600_000, 200)],
)
def test_agr_04_launcher_bad_responses_are_infra_errors(
    launcher: str, reply: bytes, status_code: int
) -> None:
    _Handler.reply, _Handler.status_code = reply, status_code
    with pytest.raises(SandboxUnavailable):
        LauncherSandbox(launcher, TOKEN).run({})


def test_agr_04_488_launcher_503_busy_vs_docker_down(launcher: str) -> None:
    _Handler.reply, _Handler.status_code = b'{"error": "busy"}', 503
    with pytest.raises(SandboxBusy):
        LauncherSandbox(launcher, TOKEN).run({})
    _Handler.reply = b'{"error": "docker_unavailable"}'
    with pytest.raises(SandboxUnavailable) as raised:
        LauncherSandbox(launcher, TOKEN).run({})
    assert not isinstance(raised.value, SandboxBusy)


def test_agr_04_launcher_unreachable_or_unset() -> None:
    with pytest.raises(SandboxUnavailable):
        LauncherSandbox("http://127.0.0.1:9", TOKEN).run({})
    with pytest.raises(SandboxUnavailable):
        LauncherSandbox("")
    with pytest.raises(SandboxUnavailable):
        LauncherSandbox("file:///etc/passwd")


def test_agr_03_prod_refuses_fake_sandbox() -> None:
    env = {
        **DEV_ENV,
        "SECRET_KEY": STRONG_KEY,
        "ALLOWED_HOSTS": "mlab.example.uz",
        "TRUSTED_PROXY_COUNT": "1",
        "SANDBOX_BACKEND": "fake",
    }
    result = run_django("config.settings.prod", env)
    assert result.returncode != 0
    assert "SANDBOX_BACKEND" in result.stderr
    bad = run_django("config.settings.dev", {**DEV_ENV, "SANDBOX_BACKEND": "docker"})
    assert bad.returncode != 0
