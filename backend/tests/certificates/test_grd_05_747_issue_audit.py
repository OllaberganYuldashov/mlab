"""GRD-05, ADM-02 (#747): sertifikat berilishi audit jurnalida — bir marta, FIO va kalitsiz."""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.db import connection, transaction

from apps.accounts.models import Role, User
from apps.audit.models import Action, AuditLog
from apps.certificates import service
from apps.certificates.models import Certificate
from apps.grading.models import FinalGrade
from apps.sections.models import Membership
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _confirm(lab: Membership, score: str, actor: User | None = None) -> None:
    url = f"/api/sections/{lab.section_id}/students/{lab.student_id}/score"
    body = {"score": score, "reason": "Yakuniy suhbat natijasi"}
    response = _client(actor or lab.section.instructor).put(url, body, format="json")
    assert response.status_code == 200, response.content


def _issued() -> list[AuditLog]:
    return list(AuditLog.objects.filter(action=Action.CERTIFICATE_ISSUED).order_by("pk"))


def test_grd_05_747_issue_is_audited_with_confirming_actor() -> None:
    lab = _approved()
    _confirm(lab, "95.00")
    cert = Certificate.objects.get()
    (log,) = _issued()
    assert log.actor == lab.section.instructor
    assert (log.target_type, log.target_id) == ("certificates.certificate", str(cert.pk))
    assert log.before == {"previously_revoked": False}
    assert log.after == {
        "issued": True,
        "score": "95.00",
        "student_id": lab.student_id,
        "course_id": lab.section.course_id,
        "section_id": lab.section_id,
    }


def test_grd_05_747_no_entry_below_90_or_on_reconfirmation() -> None:
    lab = _approved()
    _confirm(lab, "80.00")
    assert _issued() == []
    _confirm(lab, "91.00")
    _confirm(lab, "97.00")
    assert len(_issued()) == 1


def test_grd_07_747_reissue_after_revoke_is_marked() -> None:
    lab = _approved()
    _confirm(lab, "95.00")
    admin = make_user(role=Role.ADMIN, direction=None)
    service.revoke(Certificate.objects.get().pk, actor=admin, reason="Halollik buzilgan")
    _confirm(lab, "92.00", actor=admin)
    first, second = _issued()
    assert (first.before, second.before) == (
        {"previously_revoked": False},
        {"previously_revoked": True},
    )
    assert second.actor == admin
    assert second.target_id == str(Certificate.objects.get(revoked_at__isnull=True).pk)


def test_grd_05_747_no_personal_data_or_token_in_audit() -> None:
    lab = _approved()
    _confirm(lab, "95.00")
    cert = Certificate.objects.get()
    (log,) = _issued()
    raw = json.dumps([log.before, log.after], ensure_ascii=False)
    for secret in (cert.token, cert.full_name, lab.student.hemis_id, cert.instructor_name):
        assert secret not in raw


def test_grd_05_747_rolled_back_grade_leaves_no_entry() -> None:
    lab = _approved()
    with transaction.atomic():
        _grade(lab)
        assert len(_issued()) == 1
        transaction.set_rollback(True)
    assert _issued() == []
    assert not Certificate.objects.exists()


def _grade(lab: Membership) -> FinalGrade:
    return FinalGrade.objects.create(
        student=lab.student,
        course=lab.section.course,
        section=lab.section,
        recommended_score=Decimal("95.00"),
        confirmed_score=Decimal("95.00"),
        confirmed_by=lab.section.instructor,
    )


@pytest.mark.django_db(transaction=True)
def test_grd_05_747_parallel_issue_writes_one_entry() -> None:
    lab = _approved()
    grade = _grade(lab)
    service.revoke(Certificate.objects.get().pk, actor=lab.section.instructor, reason="sinov")
    barrier = threading.Barrier(4)

    def issue() -> None:
        try:
            barrier.wait(timeout=5)
            service.issue_if_eligible(grade)
        finally:
            connection.close()

    threads = [threading.Thread(target=issue) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert Certificate.objects.filter(revoked_at__isnull=True).count() == 1
    assert len(_issued()) == 2  # birinchi berish va bitta qayta berish
