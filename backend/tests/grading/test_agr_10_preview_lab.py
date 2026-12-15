"""AGR-10 (#649): o'qituvchi o'z guruhi lab'ini talaba kabi ochadi va topshiradi (ko'rib chiqish).

Preview yozuvi (`StudentAssignment.preview`) o'qituvchining o'ziga; urinishlar `practice` siyosati
bilan — rasmiy hisoblarga (yakuniy ball, jurnal, faollik, monitoring, halollik) tushmaydi.
"""

from __future__ import annotations

import io
import zipfile
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.courses.models import Topic
from apps.grading import activity, final, gradebook, service, variants
from apps.grading.content import import_labs
from apps.grading.models import Assignment, StudentAssignment, Submission, TestFile, TestKind
from apps.grading.sandbox import fake
from apps.labs.integrity import integrity_rows
from apps.monitoring.snapshot import tiles
from apps.reports import card
from apps.reports.tables import group_report, student_report
from apps.sections.models import AccessWindow, Membership
from tests.accounts.factories import make_user
from tests.grading.test_agr_07_assignment_import import content  # noqa: F401  (fixture)
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import decide_membership, make_course, make_membership, make_section

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.responses.clear()
    fake.calls.clear()
    yield
    cache.clear()


@pytest.fixture
def membership(content: Path) -> Membership:  # noqa: F811
    membership = _approved()
    Topic.objects.create(course=membership.section.course, code="M02", title="T2", order=2)
    import_labs(content, membership.section.course)
    Assignment.objects.update(topic_code="M01")
    return membership


def _base(membership: Membership, code: str = "M01") -> str:
    return f"/api/sections/{membership.section_id}/preview/labs/{code}"


def _submit(client: Any, membership: Membership, code: str = "df = 1") -> Any:
    return client.post(f"{_base(membership)}/submissions", {"code": code}, format="json")


def test_agr_10_instructor_opens_assignment_as_student(membership: Membership) -> None:
    instructor = membership.section.instructor
    AccessWindow.objects.all().delete()  # ACC-02: oyna yopiq — preview baribir ochiladi
    response = _client(instructor).get(f"{_base(membership)}/assignment")
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == Assignment.objects.get().code
    assert body["steps"]
    assert body["statement"]
    record = StudentAssignment.objects.get(student=instructor)
    assert record.preview is True
    # AGR-05: yashirin test manbasi javobda yo'q.
    hidden = TestFile.objects.filter(kind=TestKind.HIDDEN).values_list("source", flat=True)
    text = response.content.decode()
    assert all(source not in text for source in hidden if source.strip())
    # Talabaning yozuvi va varianti o'zgarmaydi.
    assert not StudentAssignment.objects.filter(student=membership.student).exists()


def test_agr_10_submit_grade_and_read_result(membership: Membership) -> None:
    instructor = membership.section.instructor
    client = _client(instructor)
    AccessWindow.objects.all().delete()
    created = _submit(client, membership)
    assert created.status_code == 202
    assert (created.json()["status"], created.json()["policy"]) == ("queued", "practice")
    assert _submit(client, membership, "df = 2").json()["code"] == "submission_pending"
    service.grade(created.json()["id"])
    detail = client.get(f"{_base(membership)}/submissions/{created.json()['id']}")
    assert detail.status_code == 200
    body = detail.json()
    assert (body["status"], body["score"]) == ("done", 100)
    assert body["understanding"] == "none"  # INT-02 savollari preview'da berilmaydi
    assert body["questions"] is None
    assert body["result"]["steps"]
    hidden = [t for s in body["result"]["steps"] for t in s["tests"] if not t["visible"]]
    assert all(set(t) == {"name", "visible", "passed", "message"} for t in hidden)
    listing = client.get(f"{_base(membership)}/submissions").json()
    assert [s["id"] for s in listing["submissions"]] == [created.json()["id"]]
    assert listing["best_final_score"] == "100.00"


def test_agr_10_admin_previews_any_section(membership: Membership) -> None:
    admin = make_user(role=Role.ADMIN)
    assert _client(admin).get(f"{_base(membership)}/assignment").status_code == 200
    assert StudentAssignment.objects.get(student=admin).preview is True


def test_agr_10_idor_foreign_instructor_student_guest(membership: Membership) -> None:
    url = f"{_base(membership)}/assignment"
    foreign = make_section(course=membership.section.course).instructor
    assert _client(foreign).get(url).status_code == 404
    assert _submit(_client(foreign), membership).status_code == 404
    assert _client(membership.student).get(url).status_code == 403
    assert _submit(_client(membership.student), membership).status_code == 403
    assert _client(make_user(role=Role.STUDENT)).get(url).status_code == 403
    from rest_framework.test import APIClient

    assert APIClient().get(url).status_code in (401, 403)
    assert StudentAssignment.objects.count() == 0
    assert Submission.objects.count() == 0


def test_agr_10_unknown_topic_and_other_course_topic_404(membership: Membership) -> None:
    instructor = membership.section.instructor
    other = make_section(course=make_course())  # boshqa kurs — boshqa o'qituvchi
    Topic.objects.create(course=other.course, code="X99", title="X", order=1)
    assert _client(instructor).get(f"{_base(membership, 'X99')}/assignment").status_code == 404
    assert _client(instructor).get(f"{_base(membership, 'NOPE')}/assignment").status_code == 404


def test_agr_10_detail_hides_foreign_and_student_submissions(membership: Membership) -> None:
    instructor = membership.section.instructor
    student_sub = _client(membership.student).post(
        "/api/labs/M01/submissions", {"code": "df = 1"}, format="json"
    )
    assert student_sub.status_code == 202
    sid = student_sub.json()["id"]
    # O'z guruhi talabasining urinishi preview yo'lida ko'rinmaydi (u uchun alohida endpoint bor).
    assert _client(instructor).get(f"{_base(membership)}/submissions/{sid}").status_code == 404
    own = _submit(_client(instructor), membership).json()["id"]
    peer = make_section(course=membership.section.course)
    peer_url = f"/api/sections/{peer.pk}/preview/labs/M01/submissions/{own}"
    assert _client(peer.instructor).get(peer_url).status_code == 404
    assert _client(membership.student).get(f"/api/submissions/{own}").status_code == 404


def test_agr_10_db_rejects_preview_record_of_student(membership: Membership) -> None:
    assignment = Assignment.objects.get()
    record = variants.assign(membership.student, assignment)
    with pytest.raises(IntegrityError), transaction.atomic():
        StudentAssignment.objects.filter(pk=record.pk).update(preview=True)
    with pytest.raises(IntegrityError), transaction.atomic():
        StudentAssignment.objects.create(
            student=make_user(),
            assignment=assignment,
            variant=record.variant,
            level=record.level,
            seed=1,
            preview=True,
        )
    # O'qituvchi uchun preview yozuvi ruxsat etilgan; uni talabaga ko'chirib bo'lmaydi.
    instructor = membership.section.instructor
    preview = variants.assign(instructor, assignment, preview=True)
    assert preview.preview is True
    StudentAssignment.objects.filter(pk=record.pk).delete()
    with pytest.raises(IntegrityError), transaction.atomic():
        StudentAssignment.objects.filter(pk=preview.pk).update(student=membership.student)


def test_agr_10_existing_regular_record_of_staff_is_409(membership: Membership) -> None:
    instructor = membership.section.instructor
    variants.assign(instructor, Assignment.objects.get())  # oldin talaba bo'lgan (preview emas)
    response = _client(instructor).get(f"{_base(membership)}/assignment")
    assert (response.status_code, response.json()["code"]) == (409, "preview_unavailable")


def _sheet(data: bytes) -> bytes:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return b"".join(
            z.read(n) for n in sorted(z.namelist()) if n.startswith("xl/") and n.endswith(".xml")
        )


def _outputs(membership: Membership, ids: list[int], now: Any) -> dict[str, Any]:
    section = membership.section
    course = section.course
    topic = Topic.objects.get(course=course, code="M01")
    cols = gradebook.columns(section)
    rows = gradebook.build(section)
    return {
        "final": final.compute_many(course, ids),
        "gradebook": [gradebook.row_payload(r) for r in rows],
        "gradebook_xlsx": _sheet(gradebook.to_xlsx(section, cols, rows)),
        "activity": activity.activity_many(course, ids, now=now),
        "tiles": tiles(section, topic, now),
        "integrity": integrity_rows(section, topic),
        "group_report": group_report(section),
        "student_report": [student_report(section, i) for i in ids],
        # RPT-06 (#650): talaba kartasi va faollik lentasi ham preview'siz.
        "card": [card.build(section, m) for i in ids if (m := card.load_student(section, i))],
        "feed": [card.feed_page(section, i, None, 50)[0] for i in ids],
    }


def _promoted_member(membership: Membership) -> User:
    """Guruhning tasdiqlangan a'zosi, keyin admin bo'lgan (a'zolik qolgan) — noodatiy holat."""
    former = decide_membership(make_membership(section=membership.section)).student
    User.objects.filter(pk=former.pk).update(role=Role.ADMIN)
    former.refresh_from_db()
    return former


def test_agr_10_preview_never_reaches_official_outputs(membership: Membership) -> None:
    """Hatto xodim guruh a'zosi bo'lib qolgan bo'lsa ham (talaba edi, keyin rol o'zgardi) preview
    urinishi rasmiy chiqishlarga tushmaydi."""
    instructor = _promoted_member(membership)
    ids = [membership.student.pk, instructor.pk]
    now = timezone.now() + timedelta(days=1)
    before = _outputs(membership, ids, now)
    client = _client(instructor)
    client.get(f"{_base(membership)}/assignment")
    sid = _submit(client, membership).json()["id"]
    service.grade(sid)
    assert Submission.objects.get(pk=sid).score == 100
    after = _outputs(membership, ids, now)
    for key, value in before.items():
        assert after[key] == value, key


def test_agr_10_preview_does_not_publish_monitoring(
    membership: Membership, monkeypatch: pytest.MonkeyPatch
) -> None:
    from apps.monitoring import realtime

    published: list[int] = []
    monkeypatch.setattr(realtime, "publish_student", lambda s, t, sid: published.append(sid))
    instructor = _promoted_member(membership)
    sid = _submit(_client(instructor), membership).json()["id"]
    service.grade(sid)
    service._publish_monitor(sid)
    assert published == []
