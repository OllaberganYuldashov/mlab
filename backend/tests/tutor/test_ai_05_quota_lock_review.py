"""AI-05, AI-06 (#434): kutilmagan xatoda kvotani qaytarish va tokenli inflight qulf."""

from __future__ import annotations

import logging
from collections.abc import Iterator

import pytest
from django.core.cache import cache

from apps.tutor import quota
from apps.tutor.models import TutorQuota
from apps.tutor.providers import fake
from tests.labs.test_lab_05_autosave import _approved, _client

pytestmark = pytest.mark.django_db

URL = "/api/labs/M01/tutor"


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.calls.clear()
    fake.responses.clear()
    yield
    fake.responses.clear()
    cache.clear()


def test_ai_05_provider_runtime_error_refunds_quota_and_hides_detail(
    settings: object, caplog: pytest.LogCaptureFixture
) -> None:
    settings.AI_DAILY_LIMIT_PER_STUDENT = 2  # type: ignore[attr-defined]
    lab = _approved()
    fake.responses.append(RuntimeError("internal secret boom"))

    with caplog.at_level(logging.ERROR, logger="mlab.tutor"):
        response = _client(lab.student).post(URL, {"question": "Gradient nima?"}, format="json")

    assert response.status_code == 500
    body = response.json()
    assert body["code"] == "ai_error"
    assert body["detail"]
    assert "internal secret boom" not in str(body)
    assert TutorQuota.objects.get(student=lab.student).used == 0
    assert TutorQuota.objects.get(student=None).used == 0
    error_logs = [r for r in caplog.records if getattr(r, "outcome", None) == "error"]
    assert len(error_logs) == 1


def test_ai_05_save_error_refunds_quota_and_hides_detail(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    lab = _approved()
    fake.responses.append("Javob")

    def boom(*args: object, **kwargs: object) -> None:
        raise RuntimeError("secret db failure")

    monkeypatch.setattr("apps.tutor.service._save", boom)

    with caplog.at_level(logging.ERROR, logger="mlab.tutor"):
        response = _client(lab.student).post(URL, {"question": "Loss nima?"}, format="json")

    assert response.status_code == 500
    body = response.json()
    assert "secret db failure" not in str(body)
    assert TutorQuota.objects.get(student=lab.student).used == 0
    assert TutorQuota.objects.get(student=None).used == 0
    error_logs = [r for r in caplog.records if getattr(r, "outcome", None) == "error"]
    assert len(error_logs) == 1


def test_ai_06_inflight_lock_token_prevents_releasing_other_requests_lock() -> None:
    lab = _approved()
    student_id = lab.student_id
    token_a = quota.acquire_inflight(student_id, 60)
    assert token_a is not None
    # Boshqa so'rov qulf ololmaydi
    assert quota.acquire_inflight(student_id, 60) is None
    # Noto'g'ri token qulfni o'chira olmaydi
    assert quota.release_inflight(student_id, "wrong-token") is False
    # TTL tugab 2-so'rov yangi token olgan holatni modellashtiramiz
    cache.delete(f"{quota.INFLIGHT_KEY_PREFIX}:{student_id}")
    token_b = quota.acquire_inflight(student_id, 60)
    assert token_b is not None
    assert token_b != token_a
    # 1-so'rov tugab o'zining eski token_a sini bo'shatmoqchi — 2-so'rov qulfi saqlanadi
    assert quota.release_inflight(student_id, token_a) is False
    # 3-so'rov hali ham band (429 ai_busy) olishi kerak
    busy = _client(lab.student).post(URL, {"question": "Salom"}, format="json")
    assert busy.status_code == 429
    assert busy.json()["code"] == "ai_busy"
    # Endi 2-so'rov o'z tokeni bilan bo'shatsa — qulf ketadi
    assert quota.release_inflight(student_id, token_b) is True
    assert _client(lab.student).post(URL, {"question": "Salom"}, format="json").status_code == 200
