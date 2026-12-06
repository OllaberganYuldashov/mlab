"""ADM-03 (I5-16, #315): tizim holati API — navbat, sandbox, AI limiti, disk.

`GET /api/admin/system-status` — faqat super admin. Har kartochka: `status` (ok | warn | fail) va
raqamlar. Secret, ichki manzil (launcher URL, Redis/DB host) va xato matni javobga chiqmaydi.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import timedelta
from typing import Any
from unittest import mock

import pytest
from django.core.cache import cache
from django.utils import timezone

from apps.accounts.models import Role
from apps.grading.models import (
    Assignment,
    Level,
    StudentAssignment,
    Submission,
    SubmissionStatus,
    Variant,
)
from apps.grading.sandbox import LauncherSandbox
from apps.monitoring import system_status
from apps.tutor import quota
from apps.tutor.models import TutorQuota
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client

pytestmark = pytest.mark.django_db

URL = "/api/admin/system-status"


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _super() -> Any:
    return _client(make_user(role=Role.SUPER_ADMIN, direction=None, is_superuser=True))


def test_adm_03_super_admin_gets_all_cards() -> None:
    response = _super().get(URL)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"checked_at", "services", "queue", "sandbox", "ai", "disk"}
    assert body["services"] == {"db": "ok", "redis": "ok"}
    assert body["queue"]["status"] == "ok"
    assert body["sandbox"] == {"status": "ok", "backend": "fake"}
    assert body["ai"]["status"] == "ok"
    assert body["disk"]["status"] in ("ok", "warn", "fail")
    assert body["disk"]["total_bytes"] > 0


@pytest.mark.parametrize("role", [Role.ADMIN, Role.INSTRUCTOR, Role.STUDENT])
def test_adm_03_only_super_admin(role: str) -> None:
    user = make_user(role=role) if role == Role.STUDENT else make_user(role=role, direction=None)
    assert _client(user).get(URL).status_code == 403


def test_adm_03_anonymous_denied() -> None:
    from rest_framework.test import APIClient

    assert APIClient().get(URL).status_code in (401, 403)


def test_adm_03_no_secrets_or_internal_addresses(settings: Any) -> None:
    settings.SANDBOX_BACKEND = "launcher"
    settings.SANDBOX_LAUNCHER_URL = "http://sandbox-launcher.internal:8080"
    with mock.patch.object(LauncherSandbox, "health", return_value=False):
        text = json.dumps(_super().get(URL).json())
    for secret in (
        "sandbox-launcher.internal",
        # Port ":8080" ko'rinishida: disk baytlari (masalan 91518808064) ichidagi tasodifiy "8080" emas.
        ":8080",
        settings.SECRET_KEY,
        settings.REDIS_URL,
        "localhost",
    ):
        assert secret not in text


# --- Navbat ---------------------------------------------------------------------------------


def test_adm_03_queue_counts_and_thresholds() -> None:
    assert system_status.queue_card({"queued": 0, "running": 0}, None)["status"] == "ok"
    assert system_status.queue_card({"queued": 25, "running": 2}, 10)["status"] == "warn"
    assert system_status.queue_card({"queued": 1, "running": 0}, 150)["status"] == "warn"
    assert system_status.queue_card({"queued": 1, "running": 0}, 900)["status"] == "fail"


def test_adm_03_queue_oldest_waiting() -> None:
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
        status=SubmissionStatus.QUEUED, created_at=timezone.now() - timedelta(minutes=5)
    )
    queue = _super().get(URL).json()["queue"]
    assert queue["queued"] == 1
    assert queue["oldest_queued_seconds"] >= 300
    assert queue["status"] == "warn"


# --- Sandbox --------------------------------------------------------------------------------


def test_adm_03_sandbox_launcher_down_is_fail(settings: Any) -> None:
    settings.SANDBOX_BACKEND = "launcher"
    settings.SANDBOX_LAUNCHER_URL = "http://launcher:8080"
    with mock.patch.object(LauncherSandbox, "health", return_value=False):
        card = _super().get(URL).json()["sandbox"]
    assert card == {"status": "fail", "backend": "launcher"}


def test_adm_03_launcher_health_never_raises() -> None:
    sandbox = LauncherSandbox("http://127.0.0.1:9")  # hech kim tinglamaydi
    assert sandbox.health() is False


# --- AI limiti ------------------------------------------------------------------------------


def test_adm_03_ai_usage_today(settings: Any) -> None:
    settings.AI_DAILY_LIMIT_TOTAL = 10
    settings.AI_DAILY_LIMIT_PER_STUDENT = 3
    today = quota.tashkent_day()
    TutorQuota.objects.create(day=today, student=None, used=8)
    TutorQuota.objects.create(day=today, student=make_user(), used=3)
    TutorQuota.objects.create(day=today, student=make_user(), used=1)
    TutorQuota.objects.create(day="2000-01-01", student=None, used=10)  # kechagi — hisobga kirmaydi
    ai = _super().get(URL).json()["ai"]
    assert ai == {
        "status": "warn",  # 80% dan
        "provider": "fake",
        "used_today": 8,
        "limit_today": 10,
        "student_limit": 3,
        "students_at_limit": 1,
    }


def test_adm_03_ai_thresholds() -> None:
    assert system_status.ai_status(0, 10) == "ok"
    assert system_status.ai_status(7, 10) == "ok"
    assert system_status.ai_status(8, 10) == "warn"
    assert system_status.ai_status(10, 10) == "fail"


# --- Disk -----------------------------------------------------------------------------------


def test_adm_03_disk_thresholds() -> None:
    assert system_status.disk_card(100, 50)["status"] == "ok"
    assert system_status.disk_card(100, 14)["status"] == "warn"
    assert system_status.disk_card(100, 4)["status"] == "fail"
    assert system_status.disk_card(100, 50)["free_percent"] == 50


def test_adm_03_degraded_cards_return_200_without_leaking_errors() -> None:
    """#421: DB yoki disk xatosida tizim holati 500 bermaydi va xato matnini sizdirmaydi."""
    from django.db import OperationalError

    with (
        mock.patch.object(
            Submission.objects, "filter", side_effect=OperationalError("secret-db-host-5432")
        ),
        mock.patch.object(
            TutorQuota.objects, "filter", side_effect=OperationalError("secret-ai-table")
        ),
        mock.patch(
            "apps.monitoring.system_status.shutil.disk_usage",
            side_effect=OSError("/mnt/secret"),
        ),
    ):
        response = _super().get(URL)

    assert response.status_code == 200
    body = response.json()
    assert body["queue"] == {
        "status": "fail",
        "queued": 0,
        "running": 0,
        "oldest_queued_seconds": None,
    }
    assert body["ai"]["status"] == "fail"
    assert body["ai"]["used_today"] == 0
    assert body["ai"]["students_at_limit"] == 0
    assert body["disk"] == {
        "status": "fail",
        "total_bytes": 0,
        "free_bytes": 0,
        "free_percent": 0,
    }
    raw = json.dumps(body)
    for leaked in ("secret-db-host-5432", "secret-ai-table", "/mnt/secret", "OperationalError"):
        assert leaked not in raw
