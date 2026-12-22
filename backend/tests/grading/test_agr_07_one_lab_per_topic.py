"""AGR-07, LAB-12 (#559, #538 F1): bir mavzu — bir laboratoriya.

A01 va A02 ikkalasi M02 da edi: `_topic_assignment()` doim A01 ni qaytarardi, A02 berilmasdi.
Import endi ikkinchi lab bog'langan mavzuni rad etadi; 15 topshiriqning har biri o'z mavzusida.
"""

from __future__ import annotations

import shutil
from collections import Counter
from datetime import timedelta
from pathlib import Path

import pytest
from django.utils import timezone

from apps.courses.content import ContentError, load_course
from apps.courses.models import Topic
from apps.grading.content import import_labs, load_labs
from apps.grading.models import Assignment
from apps.sections.models import AccessWindow, WindowMode
from tests.grading.test_agr_07_assignment_import import content  # noqa: F401  (fixture)
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_course

CONTENT = Path(__file__).resolve().parents[3] / "content"


def test_agr_07_second_lab_on_same_topic_is_rejected(content: Path) -> None:  # noqa: F811
    first = content / "labs" / "A01-pandas"
    second = content / "labs" / "A02-boshqa"
    shutil.copytree(first, second)
    meta = second / "assignment.yaml"
    meta.write_text(meta.read_text(encoding="utf-8").replace("code: A01", "code: A02"), "utf-8")

    with pytest.raises(ContentError) as exc:
        load_labs(content)
    assert exc.value.path == "labs/A02-boshqa/assignment.yaml"
    assert "bir mavzu — bir lab" in exc.value.message
    assert "A01" in exc.value.message


@pytest.mark.usefixtures("public_only_content")
def test_agr_07_course_labs_each_on_own_topic() -> None:
    labs = load_labs(CONTENT)
    per_topic = Counter(lab.topic for lab in labs)
    assert [t for t, n in per_topic.items() if n > 1] == []
    topics = {lab.code: lab.topic for lab in labs}
    assert (topics["A01"], topics["A02"]) == ("M01", "M02")


@pytest.mark.django_db
@pytest.mark.usefixtures("public_only_content")
def test_agr_07_every_course_lab_is_reachable_from_its_topic() -> None:
    """15/15: har topshiriq o'z mavzusi oynasi ochilganda talabaga beriladi."""
    course = make_course()
    for item in load_course(CONTENT).topics:
        Topic.objects.create(course=course, code=item.code, title=item.title, order=item.order)
    import_labs(CONTENT, course)
    membership = _approved(open_window=False, course=course)
    client = _client(membership.student)

    served = {}
    for assignment in Assignment.objects.filter(course=course):
        topic = Topic.objects.get(course=course, code=assignment.topic_code)
        AccessWindow.objects.get_or_create(
            section=membership.section,
            topic=topic,
            defaults={
                "mode": WindowMode.OPEN_NOW,
                "opens_at": timezone.now() - timedelta(minutes=1),
            },
        )
        response = client.get(f"/api/labs/{topic.code}/assignment")
        assert response.status_code == 200, (topic.code, response.content)
        served[topic.code] = response.json()["code"]

    assert sorted(served.values()) == [f"A{n:02d}" for n in range(1, 16)]
    assert served["M02"] == "A02"
