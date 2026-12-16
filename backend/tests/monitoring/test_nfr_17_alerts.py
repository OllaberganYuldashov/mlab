"""NFR-17, ADM-03 (#551, ARX-03): email ogohlantirish — 5xx, navbat, sandbox va disk.

Beat har daqiqada `check_alerts` ni chaqiradi; chegaradan oshgan tekshiruv uchun egasiga bitta
email, 30 daqiqa ichida takrorlanmaydi (Redis kaliti). Email'da faqat raqam va holat — secret,
ichki manzil va shaxsiy ma'lumot yo'q. Email backend testlarda — locmem (`mail.outbox`).
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest import mock

import pytest
from django.conf import settings as django_settings
from django.core import mail
from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.http import HttpRequest, HttpResponse
from django.utils import timezone

from apps.grading.models import (
    Assignment,
    Level,
    StudentAssignment,
    Submission,
    SubmissionStatus,
    Variant,
)
from apps.grading.sandbox import LauncherSandbox
from apps.monitoring import alerts, tasks
from tests.labs.test_lab_05_autosave import _approved

pytestmark = pytest.mark.django_db

NOW = datetime(2026, 12, 16, 10, 0, tzinfo=UTC)
OWNER = "owner@example.uz"


@pytest.fixture(autouse=True)
def _clean(settings: Any) -> Iterator[None]:
    settings.ALERT_EMAIL_TO = [OWNER]
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    cache.clear()
    yield
    cache.clear()


def _errors(count: int, at: datetime = NOW) -> None:
    for _ in range(count):
        alerts.record_server_error(at)


def _queued(minutes_ago: int) -> None:
    lab = _approved()
    assignment = Assignment.objects.create(
        course=lab.section.course, code="A01", title="A", topic_code="M01", statement="s"
    )
    variant = Variant.objects.create(assignment=assignment, level=Level.BASIC, number=1, params={})
    record = StudentAssignment.objects.create(
        student=lab.student, assignment=assignment, variant=variant, level=Level.BASIC, seed=1
    )
    submission = Submission.objects.create(student_assignment=record, code="x")
    Submission.objects.filter(pk=submission.pk).update(
        status=SubmissionStatus.QUEUED, created_at=timezone.now() - timedelta(minutes=minutes_ago)
    )


# --- 5xx hisoblagichi (middleware -> Redis daqiqalik kalit) ----------------------------------


def _middleware(status: int) -> alerts.ServerErrorCounterMiddleware:
    return alerts.ServerErrorCounterMiddleware(lambda request: HttpResponse(status=status))


@pytest.mark.parametrize(("status", "counted"), [(200, 0), (404, 0), (499, 0), (500, 1), (503, 1)])
def test_nfr_17_middleware_counts_only_server_errors(status: int, counted: int) -> None:
    response = _middleware(status)(HttpRequest())
    assert response.status_code == status
    assert alerts.recent_server_errors(timezone.now()) == counted


def test_nfr_17_middleware_async_path_counts_too() -> None:
    async def get_response(request: HttpRequest) -> HttpResponse:
        return HttpResponse(status=500)

    middleware = alerts.ServerErrorCounterMiddleware(get_response)
    response = asyncio.run(middleware(HttpRequest()))
    assert response.status_code == 500
    assert alerts.recent_server_errors(timezone.now()) == 1


def test_nfr_17_middleware_never_breaks_response_when_redis_fails() -> None:
    with mock.patch.object(cache, "incr", side_effect=ConnectionError("redis down")):
        response = _middleware(500)(HttpRequest())
    assert response.status_code == 500


def test_nfr_17_middleware_is_installed_early() -> None:
    chain = list(django_settings.MIDDLEWARE)
    assert chain.index("apps.monitoring.alerts.ServerErrorCounterMiddleware") == 1


def test_nfr_17_counts_only_last_five_minutes() -> None:
    _errors(3, NOW - timedelta(minutes=6))  # oynadan tashqarida
    _errors(2, NOW - timedelta(minutes=4))
    _errors(1, NOW)
    assert alerts.recent_server_errors(NOW) == 3


# --- Chegaralar va bitta email ---------------------------------------------------------------


def test_nfr_17_no_email_below_threshold(settings: Any) -> None:
    settings.ALERT_5XX_THRESHOLD = 10
    _errors(9)
    assert alerts.check_and_notify(NOW) == []
    assert mail.outbox == []


def test_nfr_17_one_email_above_threshold_not_repeated_within_30_minutes(settings: Any) -> None:
    settings.ALERT_5XX_THRESHOLD = 10
    _errors(10)
    assert alerts.check_and_notify(NOW) == ["5xx"]
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == [OWNER]
    assert "5xx" in message.subject
    assert "10" in message.body

    # Keyingi daqiqalarda ham chegara ustida — 30 daqiqa ichida takroriy email yo'q.
    for minute in (1, 10, 29):
        at = NOW + timedelta(minutes=minute)
        _errors(10, at)
        assert alerts.check_and_notify(at) == []
    assert len(mail.outbox) == 1

    # 30 daqiqadan keyin muammo davom etsa — yana bitta.
    later = NOW + timedelta(minutes=31)
    _errors(10, later)
    assert alerts.check_and_notify(later) == ["5xx"]
    assert len(mail.outbox) == 2


def test_nfr_17_queue_alert_on_long_wait(settings: Any) -> None:
    settings.ALERT_QUEUE_WAIT_SECONDS = 600
    _queued(minutes_ago=5)
    assert alerts.check_and_notify() == []
    Submission.objects.update(created_at=timezone.now() - timedelta(minutes=15))
    assert alerts.check_and_notify() == ["queue"]
    assert "navbat" in mail.outbox[0].body.lower()


def test_nfr_17_queue_alert_on_depth(settings: Any) -> None:
    settings.ALERT_QUEUE_DEPTH = 3
    # Bitta talaba topshirig'ida bitta ochiq urinish (DB cheklovi) — chuqurlik `queue_depth` dan.
    depth = "apps.monitoring.system_status.grading.queue_depth"
    with mock.patch(depth, return_value={"queued": 2, "running": 2}):
        assert alerts.check_and_notify() == []
    with mock.patch(depth, return_value={"queued": 3, "running": 2}):
        assert alerts.check_and_notify() == ["queue"]
    assert "3 ta kutmoqda" in mail.outbox[0].body


def test_nfr_17_sandbox_alert_without_internal_address(settings: Any) -> None:
    settings.SANDBOX_BACKEND = "launcher"
    settings.SANDBOX_LAUNCHER_URL = "http://sandbox-launcher.internal:8080"
    with mock.patch.object(LauncherSandbox, "health", return_value=False):
        assert alerts.check_and_notify() == ["sandbox"]
    body = f"{mail.outbox[0].subject}\n{mail.outbox[0].body}"
    assert "sandbox-launcher.internal" not in body
    assert ":8080" not in body
    assert django_settings.SECRET_KEY not in body


def test_nfr_17_disk_alert(settings: Any) -> None:
    settings.ALERT_DISK_FREE_PERCENT = 10
    usage = mock.Mock(total=100 * 2**30, free=5 * 2**30)
    with mock.patch("apps.monitoring.system_status.shutil.disk_usage", return_value=usage):
        assert alerts.check_and_notify() == ["disk"]
    assert "5%" in mail.outbox[0].body


def test_nfr_17_several_problems_in_one_email(settings: Any) -> None:
    settings.ALERT_5XX_THRESHOLD = 1
    settings.ALERT_DISK_FREE_PERCENT = 10
    _errors(1, timezone.now())
    usage = mock.Mock(total=100, free=1)
    with mock.patch("apps.monitoring.system_status.shutil.disk_usage", return_value=usage):
        assert sorted(alerts.check_and_notify()) == ["5xx", "disk"]
    assert len(mail.outbox) == 1


def test_nfr_17_healthy_system_sends_nothing() -> None:
    usage = mock.Mock(total=100, free=50)
    with mock.patch("apps.monitoring.system_status.shutil.disk_usage", return_value=usage):
        assert alerts.check_and_notify() == []
    assert mail.outbox == []


def test_nfr_17_disabled_without_recipients(settings: Any) -> None:
    settings.ALERT_EMAIL_TO = []
    settings.ALERT_5XX_THRESHOLD = 1
    _errors(5, timezone.now())
    assert alerts.check_and_notify() == []
    assert mail.outbox == []


def test_nfr_17_failed_send_is_retried_next_minute(settings: Any) -> None:
    settings.ALERT_5XX_THRESHOLD = 1
    _errors(1)
    with mock.patch.object(alerts, "send_mail", side_effect=OSError("smtp down")):
        assert alerts.check_and_notify(NOW) == []
    # Yuborilmagan ogohlantirish "yuborildi" deb belgilanmaydi — keyingi daqiqada qayta urinadi.
    later = NOW + timedelta(minutes=1)
    _errors(1, later)
    assert alerts.check_and_notify(later) == ["5xx"]
    assert len(mail.outbox) == 1


def test_nfr_17_check_failure_does_not_stop_other_checks(settings: Any) -> None:
    settings.ALERT_5XX_THRESHOLD = 1
    _errors(1, timezone.now())
    with mock.patch(
        "apps.monitoring.system_status.grading.queue_depth", side_effect=RuntimeError("db")
    ):
        kinds = alerts.check_and_notify()
    # Navbatni o'qib bo'lmadi — bu ham muammo (system_status: fail), 5xx esa baribir yuboriladi.
    assert sorted(kinds) == ["5xx", "queue"]


# --- Beat va buyruq --------------------------------------------------------------------------


def test_nfr_17_beat_runs_check_every_minute() -> None:
    entry = django_settings.CELERY_BEAT_SCHEDULE["check-alerts"]
    assert entry == {"task": "apps.monitoring.tasks.check_alerts", "schedule": 60.0}


def test_nfr_17_task_delegates_to_alerts(settings: Any) -> None:
    settings.ALERT_5XX_THRESHOLD = 1
    _errors(1, timezone.now())
    assert tasks.check_alerts() == ["5xx"]


def test_nfr_17_send_test_alert_command() -> None:
    call_command("send_test_alert")
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == [OWNER]
    assert "sinov" in mail.outbox[0].subject.lower()


def test_nfr_17_send_test_alert_requires_recipients(settings: Any) -> None:
    settings.ALERT_EMAIL_TO = []
    with pytest.raises(CommandError, match="ALERT_EMAIL_TO"):
        call_command("send_test_alert")
    assert mail.outbox == []


def test_nfr_17_send_test_alert_reports_smtp_failure_without_secret(settings: Any) -> None:
    settings.EMAIL_HOST_PASSWORD = "app-password-should-not-leak"
    with (
        mock.patch(
            "apps.monitoring.management.commands.send_test_alert.send_mail",
            side_effect=OSError("auth failed"),
        ),
        pytest.raises(CommandError) as excinfo,
    ):
        call_command("send_test_alert")
    assert "app-password-should-not-leak" not in str(excinfo.value)
    assert "OSError" in str(excinfo.value)
