"""#547 (AGR-03, AGR-04, NFR-03; S-06): ketma-ket vaqt tugashidan keyin topshirish cooldown'i.

Launcher slotlari 2 ta: bitta talaba osilib qoladigan kod bilan navbatni to'xtatmasin. Ketma-ket
`TIMEOUT_STREAK` ta urinishda vaqt tugasa — keyingi topshirish `COOLDOWN` dan keyin (429
`submission_cooldown`, `Retry-After`); o'qituvchi halollik panelida `repeated_timeout`
belgisini ko'radi.
Sandbox — `FakeSandbox` (talaba kodi bajarilmaydi, AGR-03).
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from django.core.cache import cache
from django.utils import timezone

from apps.courses.models import Topic
from apps.grading import service
from apps.grading.code_flags import REPEATED_TIMEOUT
from apps.grading.content import import_labs
from apps.grading.models import Assignment, Submission
from apps.grading.sandbox import fake
from apps.sections.models import Membership
from tests.grading.test_agr_07_assignment_import import content  # noqa: F401  (fixture)
from tests.grading.test_agr_07_independent import _setup_membership, ind_content  # noqa: F401
from tests.labs.test_lab_05_autosave import _approved, _client

pytestmark = pytest.mark.django_db

URL = "/api/labs/M01/submissions"
IND_URL = "/api/labs/M01/independent/submissions"
TIMEOUT = {
    "status": "code_error",
    "error": "Vaqt tugadi (umumiy 25 s)",
    "stdout": "",
    "timed_out": True,
    "tests": [],
}


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.responses.clear()
    fake.calls.clear()
    yield
    cache.clear()
    fake.responses.clear()


@pytest.fixture
def membership(content: Path) -> Membership:  # noqa: F811
    membership = _approved()
    Topic.objects.create(course=membership.section.course, code="M02", title="T2", order=2)
    import_labs(content, membership.section.course)
    Assignment.objects.update(topic_code="M01")
    return membership


def _attempt(membership: Membership, result: dict[str, Any] | None, url: str = URL) -> Any:
    """Topshiradi va (202 bo'lsa) darhol baholaydi: `result` — sandbox javobi (None — o'tdi)."""
    response = _client(membership.student).post(url, {"code": "df = 1"}, format="json")
    if response.status_code == 202:
        if result is not None:
            fake.responses.append(result)
        assert service.grade(response.json()["id"]) == "done"
    return response


def test_agr_04_547_payload_carries_total_budget(membership: Membership) -> None:
    _attempt(membership, None)
    assert fake.calls[-1]["budget"] == service.GRADING_BUDGET
    assert fake.calls[-1]["time_limit"] == service.TIME_LIMIT


def test_agr_04_547_two_timeouts_in_a_row_give_cooldown_with_retry_after(
    membership: Membership,
) -> None:
    assert _attempt(membership, TIMEOUT).status_code == 202
    assert _attempt(membership, TIMEOUT).status_code == 202
    blocked = _attempt(membership, None)
    assert blocked.status_code == 429
    body = blocked.json()
    assert body["code"] == "submission_cooldown"
    assert 55 <= body["retry_after"] <= 60
    assert blocked["Retry-After"] == str(body["retry_after"])
    assert str(body["retry_after"]) in body["detail"]
    assert Submission.objects.count() == 2  # yangi yozuv yaratilmadi

    # Cooldown o'tgach — yana topshirish mumkin.
    Submission.objects.update(finished_at=timezone.now() - service.COOLDOWN - timedelta(seconds=1))
    assert _attempt(membership, None).status_code == 202


def test_agr_04_547_single_or_interrupted_timeouts_have_no_cooldown(
    membership: Membership,
) -> None:
    assert _attempt(membership, TIMEOUT).status_code == 202
    assert _attempt(membership, None).status_code == 202  # bitta — cooldown yo'q
    assert _attempt(membership, TIMEOUT).status_code == 202  # ketma-ketlik uzildi
    assert _attempt(membership, None).status_code == 202
    flags = list(Submission.objects.values_list("code_flags", flat=True))
    assert all(REPEATED_TIMEOUT not in f for f in flags)


def test_agr_04_547_repeated_timeout_flag_for_instructor(membership: Membership) -> None:
    _attempt(membership, TIMEOUT)
    _attempt(membership, TIMEOUT)
    first, second = Submission.objects.order_by("pk")
    assert REPEATED_TIMEOUT not in first.code_flags
    assert REPEATED_TIMEOUT in second.code_flags

    from apps.labs.integrity import integrity_rows  # aylanma importsiz

    topic = Topic.objects.get(course=membership.section.course, code="M01")
    rows = integrity_rows(membership.section, topic)
    assert [r["code_flags"] for r in rows if r["student_id"] == membership.student.pk] == [
        [REPEATED_TIMEOUT]
    ]


def test_agr_04_547_cooldown_is_per_student(membership: Membership) -> None:
    _attempt(membership, TIMEOUT)
    _attempt(membership, TIMEOUT)
    other = _approved(open_window=False, course=membership.section.course)
    other.section = membership.section
    other.save(update_fields=["section"])
    assert _attempt(other, None).status_code == 202
    assert service.cooldown_left(other.student.pk) == 0
    assert service.cooldown_left(membership.student.pk) > 0


def test_agr_04_547_launcher_wall_timeout_counts_and_bad_marker_does_not() -> None:
    assert service.timed_out(TIMEOUT)
    assert not service.timed_out({**TIMEOUT, "timed_out": "true"})  # faqat haqiqiy bool
    assert not service.timed_out({"status": "ok", "tests": []})
    assert not service.timed_out(None)


def test_agr_04_547_independent_submit_also_cooled_down(ind_content: Path) -> None:  # noqa: F811
    membership = _setup_membership(ind_content)
    assert _attempt(membership, TIMEOUT, IND_URL).status_code == 202
    assert _attempt(membership, TIMEOUT, IND_URL).status_code == 202
    blocked = _attempt(membership, None, IND_URL)
    assert (blocked.status_code, blocked.json()["code"]) == (429, "submission_cooldown")
    # Lab va mustaqil topshiriq slotlari umumiy — talaba bo'yicha.
    assert _attempt(membership, None).status_code == 429
