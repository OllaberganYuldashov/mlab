"""MON-06, MON-02 (I4-02): talaba brauzeridan faollik hodisalari — heartbeat, qadam, xato."""

from __future__ import annotations

from typing import Any

import pytest
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APIClient

from apps.grading.models import Assignment, AssignmentStep
from apps.monitoring.models import ERROR_MAX_LENGTH, LiveStatus
from apps.sections.models import AccessWindow, Membership
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client

pytestmark = pytest.mark.django_db

URL = "/api/labs/M01/activity"


@pytest.fixture(autouse=True)
def _clean_cache() -> Any:
    cache.clear()
    yield
    cache.clear()


def _with_steps(membership: Membership, *keys: str) -> Membership:
    assignment = Assignment.objects.create(
        course=membership.section.course, code="A01", title="A", topic_code="M01", statement="s"
    )
    for i, key in enumerate(keys, start=1):
        AssignmentStep.objects.create(assignment=assignment, order=i, key=key, title=key, points=1)
    return membership


def _post(client: APIClient, url: str = URL, **body: Any) -> Any:
    return client.post(url, body, format="json")


def test_mon_06_heartbeat_creates_own_status() -> None:
    membership = _approved()
    response = _post(_client(membership.student))
    assert response.status_code == 204
    status = LiveStatus.objects.get()
    assert (status.student_id, status.section_id, status.step) == (
        membership.student.pk,
        membership.section.pk,
        "",
    )
    assert status.last_seen is not None


def test_mon_02_step_and_error_recorded() -> None:
    membership = _with_steps(_approved(), "s1", "s2")
    client = _client(membership.student)
    assert _post(client, step="s1").status_code == 204
    assert _post(client, step="s1", error="NameError: name 'x' is not defined").status_code == 204
    status = LiveStatus.objects.get()
    assert (status.step, status.errors_on_step, status.last_error) == (
        "s1",
        1,
        "NameError: name 'x' is not defined",
    )
    assert _post(client, step="s2").status_code == 204
    status.refresh_from_db()
    assert (status.step, status.errors_on_step) == ("s2", 0)


def test_mon_02_long_error_truncated() -> None:
    client = _client(_approved().student)
    assert _post(client, error="x" * 2000).status_code == 204
    assert len(LiveStatus.objects.get().last_error) == ERROR_MAX_LENGTH


@pytest.mark.parametrize(
    "body",
    [
        {"step": "s9"},  # topshiriqda bunday qadam yo'q
        {"step": "../x"},
        {"step": 5},
        {"error": "x" * 2001},
        {"error": ["a"]},
    ],
)
def test_mon_06_invalid_activity_rejected(body: dict[str, Any]) -> None:
    client = _client(_with_steps(_approved(), "s1").student)
    assert _post(client, **body).status_code == 400
    assert not LiveStatus.objects.exists()


def test_mon_06_student_id_in_body_is_ignored() -> None:
    """IDOR: yozuv faqat so'rov egasiniki — tanadagi boshqa talaba ID'si e'tiborsiz."""
    victim = _approved()
    attacker = _approved()
    response = _post(_client(attacker.student), student=victim.student.pk, error="boom")
    assert response.status_code == 204
    assert list(LiveStatus.objects.values_list("student_id", flat=True)) == [attacker.student.pk]


def test_mon_06_only_for_own_approved_membership() -> None:
    _approved()
    assert _post(_client(make_user())).status_code == 403  # guruhsiz talaba
    assert _post(_client(_approved().student), url="/api/labs/M99/activity").status_code == 404
    assert _post(APIClient()).status_code in (401, 403)
    instructor = APIClient()
    instructor.force_authenticate(_approved().section.instructor)
    assert _post(instructor).status_code == 403
    assert not LiveStatus.objects.exists()


def test_mon_06_closed_lab_not_recorded() -> None:
    membership = _approved(open_window=False)
    AccessWindow.objects.filter(section=membership.section).delete()
    response = _post(_client(membership.student))
    assert (response.status_code, response.json()["code"]) == (403, "lab_closed")
    assert not LiveStatus.objects.exists()


def test_mon_06_activity_throttled_per_student() -> None:
    client = _client(_approved().student)
    with override_settings(LAB_ACTIVITY_RATE="2/min"):
        codes = [_post(client).status_code for _ in range(3)]
    assert codes == [204, 204, 429]
