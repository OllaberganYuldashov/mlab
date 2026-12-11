"""ADM-02 (#438): IntegrityNote, Announcement va DirectionAdmin audit jurnali."""

from __future__ import annotations

import hashlib
from typing import Any

import pytest
from django.contrib.admin.sites import AdminSite
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.db.models import ProtectedError
from django.test import Client, RequestFactory

from apps.accounts.admin import DirectionAdmin
from apps.accounts.models import Direction, Role, User
from apps.audit.models import Action, AuditLog
from apps.chat.models import Announcement
from apps.labs.models import IntegrityNote
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_instructor

pytestmark = pytest.mark.django_db


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _note_url(section_id: int, student_id: int) -> str:
    return f"/api/sections/{section_id}/labs/M01/students/{student_id}/integrity-note"


def _ann_url(section_id: int, ann_id: int | None = None) -> str:
    base = f"/api/sections/{section_id}/announcements"
    return f"{base}/{ann_id}" if ann_id is not None else base


def test_adm_02_integrity_note_create_update_delete_audited_without_pii() -> None:
    lab = _approved()
    instructor = lab.section.instructor
    client = _client(instructor)
    url = _note_url(lab.section_id, lab.student_id)

    # 1. Yaratish
    text1 = f"Talaba {lab.student.full_name} bilan sinfda gaplashish"
    r1 = client.put(url, {"text": text1}, format="json")
    assert r1.status_code == 200
    note = IntegrityNote.objects.get()
    logs = list(AuditLog.objects.filter(target_type="labs.integritynote").order_by("id"))
    assert len(logs) == 1
    assert logs[0].action == Action.INTEGRITY_NOTE_SAVED
    assert logs[0].actor == instructor
    assert logs[0].target_id == str(note.pk)
    assert logs[0].before == {}
    assert logs[0].after == {
        "section_id": lab.section_id,
        "topic": "M01",
        "student_id": lab.student_id,
        "text_length": len(text1),
        "text_sha256": _sha(text1),
    }
    assert text1 not in str(logs[0].after)
    assert lab.student.full_name not in str(logs[0].after)

    # 2. Tahrirlash
    text2 = "Qayta tekshirildi"
    r2 = client.put(url, {"text": text2}, format="json")
    assert r2.status_code == 200
    logs = list(AuditLog.objects.filter(target_type="labs.integritynote").order_by("id"))
    assert len(logs) == 2
    assert logs[1].action == Action.INTEGRITY_NOTE_SAVED
    assert logs[1].before["text_sha256"] == _sha(text1)
    assert logs[1].after["text_sha256"] == _sha(text2)

    # 3. O'chirish
    r3 = client.put(url, {"text": ""}, format="json")
    assert r3.status_code == 204
    logs = list(AuditLog.objects.filter(target_type="labs.integritynote").order_by("id"))
    assert len(logs) == 3
    assert logs[2].action == Action.INTEGRITY_NOTE_DELETED
    assert logs[2].target_id == str(note.pk)
    assert logs[2].before["text_sha256"] == _sha(text2)
    assert logs[2].after == {}

    # 4. Mavjud bo'lmagan izohni o'chirishda ortiqcha audit yozilmaydi
    r4 = client.put(url, {"text": ""}, format="json")
    assert r4.status_code == 204
    assert AuditLog.objects.filter(target_type="labs.integritynote").count() == 3


def test_adm_02_integrity_note_idor_writes_no_audit() -> None:
    lab = _approved()
    url = _note_url(lab.section_id, lab.student_id)
    assert _client(make_instructor()).put(url, {"text": "x"}, format="json").status_code == 404
    assert _client(lab.student).put(url, {"text": "x"}, format="json").status_code == 403
    assert not AuditLog.objects.filter(target_type="labs.integritynote").exists()


def test_adm_02_announcement_create_update_delete_audited() -> None:
    lab = _approved()
    instructor = lab.section.instructor
    client = _client(instructor)

    r1 = client.post(_ann_url(lab.section_id), {"text": "Ertaga nazorat ishi"}, format="json")
    assert r1.status_code == 201
    ann_id = r1.json()["id"]
    logs = list(AuditLog.objects.filter(target_type="chat.announcement").order_by("id"))
    assert len(logs) == 1
    assert logs[0].action == Action.ANNOUNCEMENT_CREATED
    assert logs[0].actor == instructor
    assert logs[0].target_id == str(ann_id)
    assert logs[0].after == {
        "section_id": lab.section_id,
        "text_length": len("Ertaga nazorat ishi"),
        "text_sha256": _sha("Ertaga nazorat ishi"),
    }

    r2 = client.patch(_ann_url(lab.section_id, ann_id), {"text": "Juma kuni"}, format="json")
    assert r2.status_code == 200
    logs = list(AuditLog.objects.filter(target_type="chat.announcement").order_by("id"))
    assert len(logs) == 2
    assert logs[1].action == Action.ANNOUNCEMENT_UPDATED
    assert logs[1].before["text_sha256"] == _sha("Ertaga nazorat ishi")
    assert logs[1].after["text_sha256"] == _sha("Juma kuni")

    r3 = client.delete(_ann_url(lab.section_id, ann_id))
    assert r3.status_code == 204
    logs = list(AuditLog.objects.filter(target_type="chat.announcement").order_by("id"))
    assert len(logs) == 3
    assert logs[2].action == Action.ANNOUNCEMENT_DELETED
    assert logs[2].target_id == str(ann_id)
    assert logs[2].before["text_sha256"] == _sha("Juma kuni")
    assert logs[2].after == {}


def test_adm_02_announcement_idor_writes_no_audit() -> None:
    lab = _approved()
    ann = Announcement.objects.create(
        section=lab.section, author=lab.section.instructor, text="E'lon"
    )
    AuditLog.objects.filter(target_type="chat.announcement").count()
    stranger = _client(make_instructor())
    student = _client(lab.student)

    assert stranger.post(_ann_url(lab.section_id), {"text": "x"}, format="json").status_code == 404
    assert (
        stranger.patch(_ann_url(lab.section_id, ann.pk), {"text": "y"}, format="json").status_code
        == 404
    )
    assert stranger.delete(_ann_url(lab.section_id, ann.pk)).status_code == 404
    assert student.post(_ann_url(lab.section_id), {"text": "x"}, format="json").status_code == 403
    assert not AuditLog.objects.filter(target_type="chat.announcement").exists()


def _admin_req(actor: User) -> Any:
    req = RequestFactory().post("/admin/accounts/direction/")
    req.user = actor
    return req


def test_adm_02_direction_admin_save_and_delete_audited() -> None:
    admin = make_user(role=Role.ADMIN, direction=None)
    ma = DirectionAdmin(Direction, AdminSite())
    req = _admin_req(admin)

    # 1. Yaratish
    obj = Direction(name="Sun'iy intellekt")
    form = ma.get_form(req)(data={"name": "Sun'iy intellekt"}, instance=obj)
    assert form.is_valid()
    ma.save_model(req, obj, form, change=False)

    # 2. Tahrirlash
    form_edit = ma.get_form(req)(data={"name": "Data Science"}, instance=obj)
    assert form_edit.is_valid()
    obj.name = "Data Science"
    ma.save_model(req, obj, form_edit, change=True)

    # 3. O'chirish
    deleted_id = str(obj.pk)
    ma.delete_model(req, obj)

    logs = list(AuditLog.objects.filter(target_type="accounts.direction").order_by("id"))
    assert [(entry.action, entry.actor_id, entry.target_id) for entry in logs] == [
        (Action.DIRECTION_CREATED, admin.pk, deleted_id),
        (Action.DIRECTION_UPDATED, admin.pk, deleted_id),
        (Action.DIRECTION_DELETED, admin.pk, deleted_id),
    ]
    assert logs[0].before == {}
    assert logs[0].after == {"name": "Sun'iy intellekt"}
    assert logs[1].before == {"name": "Sun'iy intellekt"}
    assert logs[1].after == {"name": "Data Science"}
    assert logs[2].before == {"name": "Data Science"}
    assert logs[2].after == {}


def test_adm_02_direction_admin_bulk_delete_and_protected_rollback() -> None:
    admin = make_user(role=Role.ADMIN, direction=None)
    ma = DirectionAdmin(Direction, AdminSite())
    req = _admin_req(admin)

    d1 = Direction.objects.create(name="D1")
    d2 = Direction.objects.create(name="D2")
    ma.delete_queryset(req, Direction.objects.filter(pk__in=[d1.pk, d2.pk]))
    assert (
        AuditLog.objects.filter(
            action=Action.DIRECTION_DELETED, target_type="accounts.direction"
        ).count()
        == 2
    )

    # PROTECT xatosida audit yozuvi ham bekor qilinadi
    d3 = Direction.objects.create(name="Band")
    make_user(role=Role.STUDENT, direction=d3)
    with pytest.raises(ProtectedError):
        ma.delete_model(req, d3)
    assert not AuditLog.objects.filter(
        target_type="accounts.direction", target_id=str(d3.pk)
    ).exists()


def test_adm_02_non_staff_forbidden_from_direction_admin() -> None:
    instructor = make_user(role=Role.INSTRUCTOR, direction=None, password="secret-pass-value")
    client = Client()
    client.force_login(instructor)
    res = client.post("/admin/accounts/direction/add/", {"name": "Test"})
    assert res.status_code in (302, 403)
    assert not Direction.objects.filter(name="Test").exists()
    assert not AuditLog.objects.filter(target_type="accounts.direction").exists()


@pytest.mark.django_db(transaction=True)
def test_adm_02_migration_0008_reversible() -> None:
    executor = MigrationExecutor(connection)
    targets = [("audit", "0008_integrity_announcement_direction_actions")]
    executor.migrate([("audit", "0007_chat_message_deleted_action")])
    executor.loader.build_graph()
    executor.migrate(targets)
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT convalidated FROM pg_constraint WHERE conname = 'audit_auditlog_action_valid'"
        )
        assert cursor.fetchone()[0] is True
    # #560: audit'ni 0008 da qoldirmaymiz — keyingi tranzaksion testlar yangi amallarni yozadi.
    executor.loader.build_graph()
    executor.migrate(executor.loader.graph.leaf_nodes())
