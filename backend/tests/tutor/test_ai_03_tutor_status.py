"""AI-01, AI-03, AI-05 (I4-15, #231): AI paneli holati (`GET /api/labs/{code}/tutor/status`).

Talaba panel ochilganda joriy AI rejimini va kunlik qolgan limitini ko'radi; GET urinish
hisoblagichini oshirmaydi va POST throttle'ini sarflamaydi. Begona/o'qituvchi/anon — rad.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta

import pytest
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.courses.models import AiMode, Topic
from apps.sections.models import AccessWindow, Membership, WindowMode
from apps.tutor.providers import fake
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _client
from tests.sections.factories import decide_membership, make_membership, make_section

pytestmark = pytest.mark.django_db

ASK_URL = "/api/labs/M01/tutor"
URL = "/api/labs/M01/tutor/status"


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.calls.clear()
    fake.responses.clear()
    yield
    fake.responses.clear()
    cache.clear()


def _approved() -> Membership:
    membership = decide_membership(make_membership(section=make_section(), student=make_user()))
    topic, _ = Topic.objects.get_or_create(
        course=membership.section.course, code="M01", defaults={"title": "T", "order": 1}
    )
    AccessWindow.objects.create(
        section=membership.section,
        topic=topic,
        mode=WindowMode.OPEN_NOW,
        opens_at=timezone.now() - timedelta(minutes=1),
    )
    return membership


@override_settings(AI_DAILY_LIMIT_PER_STUDENT=5)
def test_ai_03_status_returns_mode_and_remaining_without_consuming_quota() -> None:
    lab = _approved()
    lab.section.ai_enabled = True
    lab.section.ai_max_mode = AiMode.GUIDE
    lab.section.save(update_fields=["ai_enabled", "ai_max_mode"])
    client = _client(lab.student)

    first = client.get(URL)
    assert first.status_code == 200
    assert first.json() == {
        "mode": "guide",
        "remaining": 5,
        "limit": 5,
        "hearts": 10,
        "hearts_max": 10,
        "next_heart_at": None,
        "help": {"level": 2, "next": None},
        "reason": None,
    }

    # Takroriy GET limitni kamaytirmaydi
    second = client.get(URL)
    assert second.status_code == 200
    assert second.json()["remaining"] == 5

    # POST dan keyin remaining 1 ga kamayadi
    fake.responses.append("O'ylab ko'ring.")
    ask = client.post(ASK_URL, {"question": "Yordam bering"}, format="json")
    assert ask.status_code == 200
    assert ask.json()["remaining"] == 4

    after = client.get(URL)
    assert after.status_code == 200
    assert after.json()["next_heart_at"] is not None
    assert {k: v for k, v in after.json().items() if k != "next_heart_at"} == {
        "mode": "guide",
        "remaining": 4,
        "limit": 5,
        "hearts": 9,
        "hearts_max": 10,
        "help": {"level": 2, "next": None},
        "reason": None,
    }


def test_ai_03_status_reports_disabled_and_proctored_reasons() -> None:
    lab = _approved()
    client = _client(lab.student)

    lab.section.ai_enabled = False
    lab.section.save(update_fields=["ai_enabled"])
    disabled = client.get(URL)
    assert disabled.status_code == 200
    assert disabled.json()["mode"] == "off"
    assert disabled.json()["reason"] == "ai_disabled"

    lab.section.ai_enabled = True
    lab.section.save(update_fields=["ai_enabled"])
    AccessWindow.objects.filter(section=lab.section).update(proctored=True)
    proctored = client.get(URL)
    assert proctored.status_code == 200
    assert proctored.json()["mode"] == "off"
    assert proctored.json()["reason"] == "ai_proctored"


def test_ai_03_status_auth_and_idor() -> None:
    lab = _approved()

    assert APIClient().get(URL).status_code == 403
    assert _client(make_user(role=Role.INSTRUCTOR)).get(URL).status_code == 403
    assert _client(make_user(role=Role.STUDENT)).get(URL).status_code == 403
    assert _client(lab.student).get("/api/labs/M99/tutor/status").status_code == 404
