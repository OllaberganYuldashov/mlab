"""AI-01, SET-01 (#563, #538 F7): topshiriq darajasidagi default AI rejimi.

SRS AI-01: "Default topshiriqda, chegara guruh sozlamasida". `Assignment.ai_mode` (`assignment.yaml`
dagi ixtiyoriy `ai_mode`, default `full`) mavzu topshirig'ining rejimi; samarali rejim —
`min(topshiriq, guruh chegarasi)`. Topshiriq `off` — tutor 403 `ai_disabled`.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from django.core.cache import cache
from django.db import IntegrityError, transaction

from apps.courses.content import ContentError
from apps.courses.models import AiMode
from apps.grading.content import import_labs, load_labs
from apps.grading.models import Assignment
from apps.sections.models import Membership
from apps.tutor.models import TutorRequest
from apps.tutor.providers import fake
from tests.grading.test_agr_07_assignment_import import content  # noqa: F401  (fixture)
from tests.labs.test_lab_05_autosave import _client
from tests.sections.factories import make_course
from tests.tutor.test_ai_01_modes import _approved

pytestmark = pytest.mark.django_db

ASK = "/api/labs/M01/tutor"
STATUS = "/api/labs/M01/tutor/status"
CONTENT = Path(__file__).resolve().parents[3] / "content"


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.calls.clear()
    fake.responses.clear()
    yield
    fake.responses.clear()
    cache.clear()


def _lab(cap: AiMode, task: AiMode | None) -> Membership:
    membership = _approved()
    section = membership.section
    section.ai_enabled = True
    section.ai_max_mode = cap
    section.save(update_fields=["ai_enabled", "ai_max_mode"])
    if task is not None:
        Assignment.objects.create(
            course=section.course,
            code="A01",
            title="A",
            topic_code="M01",
            statement="s",
            ai_mode=task,
        )
    return membership


@pytest.mark.parametrize(
    ("cap", "task", "expected"),
    [
        (AiMode.EXPLAIN, AiMode.GUIDE, AiMode.GUIDE),  # topshiriq chegaradan past — topshiriq
        (AiMode.EXPLAIN, AiMode.FULL, AiMode.EXPLAIN),  # topshiriq yuqori — guruh chegarasi
        (AiMode.FULL, AiMode.EXPLAIN, AiMode.EXPLAIN),
        (AiMode.GUIDE, None, AiMode.GUIDE),  # mavzuda lab yo'q — default full, chegara bilan
        (AiMode.FULL, None, AiMode.FULL),
    ],
)
def test_ai_01_563_status_uses_assignment_mode_capped_by_section(
    cap: AiMode, task: AiMode | None, expected: AiMode
) -> None:
    membership = _lab(cap, task)
    response = _client(membership.student).get(STATUS)
    assert response.status_code == 200
    assert response.json()["mode"] == expected.value
    assert response.json()["reason"] is None


def test_ai_01_563_assignment_guide_drives_prompt_and_log() -> None:
    membership = _lab(AiMode.FULL, AiMode.GUIDE)
    response = _client(membership.student).post(ASK, {"question": "Gradient nima?"}, format="json")
    assert response.status_code == 200
    assert len(fake.calls) == 1
    assert TutorRequest.objects.get(student=membership.student).mode == AiMode.GUIDE


def test_ai_01_563_assignment_off_denies_tutor() -> None:
    membership = _lab(AiMode.FULL, AiMode.OFF)
    client = _client(membership.student)
    response = client.post(ASK, {"question": "Gradient nima?"}, format="json")
    assert response.status_code == 403
    assert response.json()["code"] == "ai_disabled"
    assert not fake.calls
    status = client.get(STATUS).json()
    assert (status["mode"], status["reason"]) == ("off", "ai_disabled")


def test_ai_01_563_other_course_assignment_is_ignored() -> None:
    """Begona kursning shu kodli mavzusidagi `off` topshiriq bu guruhga ta'sir qilmaydi."""
    membership = _lab(AiMode.FULL, None)
    Assignment.objects.create(
        course=make_course(), code="A01", title="A", topic_code="M01", statement="s", ai_mode="off"
    )
    assert _client(membership.student).get(STATUS).json()["mode"] == "full"


def test_ai_01_563_db_rejects_unknown_mode() -> None:
    course = make_course()
    with pytest.raises(IntegrityError), transaction.atomic():
        Assignment.objects.create(
            course=course, code="A01", title="A", topic_code="M01", statement="s", ai_mode="max"
        )


# --- Kontent formati: assignment.yaml dagi ixtiyoriy `ai_mode` ------------------------------


def _set_mode(root: Path, line: str | None) -> None:
    meta = root / "labs" / "A01-pandas" / "assignment.yaml"
    text = meta.read_text(encoding="utf-8")
    if line is not None:
        text = text.replace("topic: M02\n", f"topic: M02\n{line}\n")
    meta.write_text(text, encoding="utf-8")


def test_ai_01_563_import_defaults_to_full(content: Path) -> None:  # noqa: F811
    course = make_course()
    import_labs(content, course)
    assert Assignment.objects.get(course=course).ai_mode == AiMode.FULL


def test_ai_01_563_import_reads_and_updates_mode(content: Path) -> None:  # noqa: F811
    course = make_course()
    _set_mode(content, "ai_mode: guide")
    import_labs(content, course)
    assert Assignment.objects.get(course=course).ai_mode == AiMode.GUIDE

    meta = content / "labs" / "A01-pandas" / "assignment.yaml"
    meta.write_text(
        meta.read_text(encoding="utf-8").replace("ai_mode: guide", "ai_mode: off"), "utf-8"
    )
    report = import_labs(content, course)
    assert Assignment.objects.get(course=course).ai_mode == AiMode.OFF
    assert report.updated.get("assignment") == 1


def test_ai_01_563_import_accepts_unquoted_off(content: Path) -> None:  # noqa: F811
    """YAML 1.1 da `off` — `False`; kontent muallifi qo'shtirnoqsiz yozsa ham `off` bo'ladi."""
    _set_mode(content, "ai_mode: off")
    (lab,) = load_labs(content)
    assert lab.ai_mode == AiMode.OFF


@pytest.mark.parametrize("value", ["max", "Guide", "1", "true", '""'])
def test_ai_01_563_import_rejects_unknown_mode(content: Path, value: str) -> None:  # noqa: F811
    _set_mode(content, f"ai_mode: {value}")
    with pytest.raises(ContentError, match="ai_mode") as exc:
        load_labs(content)
    assert exc.value.path == "labs/A01-pandas/assignment.yaml"
    assert exc.value.line == 4


@pytest.mark.usefixtures("public_only_content")
def test_ai_01_563_course_content_keeps_default_full() -> None:
    """Qaysi lab'da AI cheklanishi — egasining kontent qarori: hozircha hech qaysi lab qo'ymaydi."""
    assert {lab.ai_mode for lab in load_labs(CONTENT)} == {AiMode.FULL}
