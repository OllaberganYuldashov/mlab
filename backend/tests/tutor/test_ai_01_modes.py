"""AI-01, AI-02, ACC-09 (I4-13, #229): Ustoz-AI rejimlari va pedagogik tizim ko'rsatmalari.

- Rejim `effective_ai_mode` orqali aniqlanadi (topshiriq default'i va guruh chegarasi).
- Nazorat rejimida (ACC-09, `AccessWindow.proctored=True`) AI o'chiq — 403 `ai_proctored`.
- `off` rejimida (guruh `ai_enabled=False` yoki `ai_max_mode=off`) — 403 `ai_disabled`.
- Har faol rejim (`guide`, `explain`, `full`) o'zining o'zbekcha pedagogik tizim ko'rsatmasiga ega
  (faqat kurs mavzulari, tayyor yechimsiz CS50 Duck) va `prompts.VERSION` bilan versiyalangan.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta

import pytest
from django.core.cache import cache
from django.utils import timezone

from apps.courses.models import AiMode, Topic
from apps.sections.models import AccessWindow, Membership, MembershipStatus, Section, WindowMode
from apps.tutor import prompts
from apps.tutor.models import TutorRequest
from apps.tutor.providers import fake
from apps.tutor.views import resolve_ai_mode
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _client
from tests.sections.factories import make_membership, make_section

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


def _approved() -> Membership:
    membership = make_membership(section=make_section(), student=make_user())
    membership.status = MembershipStatus.APPROVED
    membership.decided_at = max(timezone.now(), membership.requested_at)
    membership.decided_by = membership.section.instructor
    membership.save()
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


def _topic(section: Section, code: str = "M01") -> Topic:
    return Topic.objects.get(course=section.course, code=code)


def _set_window(section: Section, topic: Topic, *, proctored: bool) -> AccessWindow:
    now = timezone.now()
    window, _ = AccessWindow.objects.update_or_create(
        section=section,
        topic=topic,
        defaults={
            "mode": WindowMode.OPEN_NOW,
            "opens_at": now - timedelta(minutes=10),
            "closes_at": now + timedelta(minutes=50),
            "proctored": proctored,
        },
    )
    return window


# --- Rejim bo'yicha tizim ko'rsatmalari (AI-02) ----------------------------------------------


def test_ai_02_prompts_are_versioned_and_distinct_per_mode() -> None:
    assert prompts.VERSION != "v1"
    built = {
        mode: prompts.build_system_prompt(mode)
        for mode in (AiMode.GUIDE, AiMode.EXPLAIN, AiMode.FULL)
    }
    assert len(set(built.values())) == 3
    for mode, text in built.items():
        lower = text.lower()
        assert "o'zbek" in lower
        assert "machine learning" in lower
        assert "tayyor yechim" in lower
        assert mode.label.lower() in lower
    with pytest.raises(ValueError, match="off"):
        prompts.build_system_prompt(AiMode.OFF)


# --- Rejim aniqlash: effective_ai_mode + ACC-09 (AI-01, ACC-09) ------------------------------


@pytest.mark.parametrize(
    ("section_max", "task_mode", "expected"),
    [
        (AiMode.FULL, AiMode.GUIDE, AiMode.GUIDE),
        (AiMode.EXPLAIN, AiMode.FULL, AiMode.EXPLAIN),
        (AiMode.GUIDE, AiMode.EXPLAIN, AiMode.GUIDE),
        (AiMode.FULL, AiMode.FULL, AiMode.FULL),
        (AiMode.OFF, AiMode.FULL, AiMode.OFF),
        (AiMode.FULL, AiMode.OFF, AiMode.OFF),
    ],
)
def test_ai_01_resolve_ai_mode_respects_task_and_section_cap(
    section_max: AiMode, task_mode: AiMode, expected: AiMode
) -> None:
    lab = _approved()
    lab.section.ai_enabled = True
    lab.section.ai_max_mode = section_max
    lab.section.save(update_fields=["ai_enabled", "ai_max_mode"])
    mode, deny_code = resolve_ai_mode(lab.section, _topic(lab.section), task_mode=task_mode)
    assert mode == expected
    assert deny_code == ("ai_disabled" if expected == AiMode.OFF else None)


def test_ai_01_mode_off_via_max_mode_returns_403() -> None:
    lab = _approved()
    lab.section.ai_enabled = True
    lab.section.ai_max_mode = AiMode.OFF
    lab.section.save(update_fields=["ai_enabled", "ai_max_mode"])
    response = _client(lab.student).post(URL, {"question": "Gradient nima?"}, format="json")
    assert response.status_code == 403
    assert response.json()["code"] == "ai_disabled"
    assert not fake.calls


@pytest.mark.parametrize("mode", [AiMode.GUIDE, AiMode.EXPLAIN, AiMode.FULL])
def test_ai_01_endpoint_uses_mode_prompt_and_logs_mode(mode: AiMode) -> None:
    lab = _approved()
    lab.section.ai_enabled = True
    lab.section.ai_max_mode = mode
    lab.section.save(update_fields=["ai_enabled", "ai_max_mode"])
    response = _client(lab.student).post(URL, {"question": "Overfitting nima?"}, format="json")
    assert response.status_code == 200
    assert len(fake.calls) == 1
    assert fake.calls[0].system == prompts.build_system_prompt(mode)
    req = TutorRequest.objects.get(student=lab.student)
    assert req.mode == mode
    assert req.prompt_version == prompts.VERSION


# --- Nazorat rejimi (ACC-09) va izolyatsiya (IDOR) -------------------------------------------


def test_acc_09_proctored_window_disables_tutor_with_403() -> None:
    lab = _approved()
    lab.section.ai_enabled = True
    lab.section.ai_max_mode = AiMode.FULL
    lab.section.save(update_fields=["ai_enabled", "ai_max_mode"])
    _set_window(lab.section, _topic(lab.section), proctored=True)
    response = _client(lab.student).post(URL, {"question": "Yordam ber"}, format="json")
    assert response.status_code == 403
    body = response.json()
    assert body["code"] == "ai_proctored"
    assert "nazorat" in body["detail"].lower()
    assert not fake.calls


def test_acc_09_non_proctored_window_allows_tutor() -> None:
    lab = _approved()
    _set_window(lab.section, _topic(lab.section), proctored=False)
    response = _client(lab.student).post(URL, {"question": "K-means nima?"}, format="json")
    assert response.status_code == 200
    assert len(fake.calls) == 1


def test_acc_09_proctored_window_is_scoped_to_section_and_topic() -> None:
    lab = _approved()
    other_lab = _approved()
    other_topic = Topic.objects.create(course=lab.section.course, code="M02", title="T2", order=2)
    # Boshqa guruhda yoki boshqa mavzuda nazorat rejimi — bu talabaning M01 oynasiga ta'sir yo'q
    _set_window(other_lab.section, _topic(other_lab.section), proctored=True)
    _set_window(lab.section, other_topic, proctored=True)
    response = _client(lab.student).post(URL, {"question": "Regressiya nima?"}, format="json")
    assert response.status_code == 200
    assert len(fake.calls) == 1
    # Begona talaba bu endpointga kira olmaydi
    stranger = make_user()
    assert _client(stranger).post(URL, {"question": "Salom"}, format="json").status_code == 403
