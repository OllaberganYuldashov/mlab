"""COM-03 (#565, #540 F6): yangi e'lon "(tahrirlangan)" ko'rinmasin; tahrirdan keyin — ko'rinsin.

Avval `auto_now_add` va `auto_now` vaqtni alohida olardi — mikrosekund farq qilib, har yangi
e'lon tahrirlangandek ko'rinardi. Frontend `updated_at !== created_at` bilan belgilaydi.
"""

from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.chat.models import Announcement
from tests.accounts.factories import make_user
from tests.sections.factories import decide_membership, make_membership, make_section

pytestmark = pytest.mark.django_db


def _client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def test_com_03_565_new_announcement_is_not_edited() -> None:
    section = make_section()
    created = Announcement.objects.create(section=section, author=section.instructor, text="A")
    assert created.updated_at == created.created_at

    response = _client(section.instructor).post(
        f"/api/sections/{section.pk}/announcements", {"text": "Salom"}, format="json"
    )
    assert response.status_code == 201, response.content
    body = response.json()
    assert body["updated_at"] == body["created_at"]


def test_com_03_565_edit_moves_updated_at_only() -> None:
    section = make_section()
    item = Announcement.objects.create(section=section, author=section.instructor, text="A")
    url = f"/api/sections/{section.pk}/announcements/{item.pk}"
    assert _client(section.instructor).patch(url, {"text": "B"}, format="json").status_code in (
        200,
        204,
    )
    before = item.created_at
    item.refresh_from_db()
    assert item.created_at == before
    assert item.updated_at > item.created_at

    student = decide_membership(make_membership(section=section, student=make_user())).student
    row = _client(student).get("/api/me/announcements").json()["announcements"][0]
    assert row["updated_at"] != row["created_at"]


def _migrate_to_latest() -> None:
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    executor = MigrationExecutor(connection)
    executor.migrate(executor.loader.graph.leaf_nodes())


@pytest.mark.django_db(transaction=True)
def test_com_03_565_migration_fixes_old_rows_and_is_reversible() -> None:
    from datetime import timedelta

    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    _migrate_to_latest()
    section = make_section()
    fake = Announcement.objects.create(section=section, author=section.instructor, text="A")
    real = Announcement.objects.create(section=section, author=section.instructor, text="B")
    Announcement.objects.filter(pk=fake.pk).update(
        updated_at=fake.created_at + timedelta(microseconds=37)
    )
    Announcement.objects.filter(pk=real.pk).update(
        updated_at=real.created_at + timedelta(minutes=5)
    )
    executor = MigrationExecutor(connection)
    executor.migrate([("chat", "0003_chat_extensions")])
    executor.loader.build_graph()
    executor.migrate([("chat", "0004_announcement_same_timestamps")])
    _migrate_to_latest()

    fake.refresh_from_db()
    real.refresh_from_db()
    assert fake.updated_at == fake.created_at  # mikrosekund farqi — tahrir emas
    assert real.updated_at - real.created_at == timedelta(minutes=5)  # haqiqiy tahrir qoladi
