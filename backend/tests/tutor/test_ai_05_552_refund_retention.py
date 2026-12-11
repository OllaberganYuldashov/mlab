"""#552 (AI-05, AI-06, SRS 7; S-10, ARX-06): kvota faqat vaqtinchalik xatoda qaytadi va AI
murojaatlari 183 kundan keyin tozalanadi. Provayder — `fake` (AI-04: tashqi chaqiruv yo'q).
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta

import pytest
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from apps.tutor import tasks
from apps.tutor.models import TutorOutcome, TutorQuota, TutorRequest
from apps.tutor.providers import AiUnavailable, fake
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


@pytest.mark.parametrize(
    ("reason", "refunded"),
    [
        ("timeout", True),
        ("unavailable", True),  # 5xx yoki tarmoq — urinishlar tugadi
        ("bad_response", False),  # masalan, xavfsizlik filtri bloklagan
        ("upstream", False),  # 4xx
        ("rate_limited", False),  # 429 ham 4xx (issue: faqat timeout, 5xx, tarmoq)
    ],
)
def test_ai_05_552_quota_refunded_only_on_transient_errors(reason: str, refunded: bool) -> None:
    lab = _approved()
    fake.responses.append(AiUnavailable(reason))
    response = _client(lab.student).post(URL, {"question": "Salom"}, format="json")
    assert response.status_code == 503
    assert response.json()["code"] == "ai_unavailable"
    used = 0 if refunded else 1
    assert TutorQuota.objects.get(student=lab.student).used == used
    assert TutorQuota.objects.get(student=None).used == used
    assert AiUnavailable(reason).refundable is refunded


def _request(lab: object, days_ago: float) -> TutorRequest:
    return TutorRequest.objects.create(
        student=lab.student,  # type: ignore[attr-defined]
        section=lab.section,  # type: ignore[attr-defined]
        topic=lab.section.course.topics.get(code="M01"),  # type: ignore[attr-defined]
        mode="explain",
        question="savol",
        answer="javob",
        outcome=TutorOutcome.OK,
        prompt_version="v1",
        created_at=timezone.now() - timedelta(days=days_ago),
    )


def test_ai_06_552_purge_deletes_only_older_than_retention(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert settings.AI_RETENTION_DAYS == 183
    lab = _approved()
    monkeypatch.setattr(tasks, "PURGE_BATCH", 2)  # bir necha partiya
    old = [_request(lab, 183.1) for _ in range(5)]
    keep = [_request(lab, 182.9), _request(lab, 1)]
    assert tasks.purge_old_tutor_requests() == len(old)
    assert set(TutorRequest.objects.values_list("pk", flat=True)) == {r.pk for r in keep}
    assert tasks.purge_old_tutor_requests() == 0  # idempotent


def test_ai_06_552_retention_days_from_settings(settings: object) -> None:
    settings.AI_RETENTION_DAYS = 10  # type: ignore[attr-defined]
    lab = _approved()
    _request(lab, 11)
    fresh = _request(lab, 9)
    assert tasks.purge_old_tutor_requests() == 1
    assert list(TutorRequest.objects.values_list("pk", flat=True)) == [fresh.pk]


def test_ai_06_552_purge_is_scheduled_daily() -> None:
    entry = settings.CELERY_BEAT_SCHEDULE["purge-old-tutor-requests"]
    assert entry["task"] == "apps.tutor.tasks.purge_old_tutor_requests"
    assert entry["schedule"] == 24 * 60 * 60.0
