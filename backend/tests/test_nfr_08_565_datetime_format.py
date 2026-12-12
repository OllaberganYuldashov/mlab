"""NFR-08 (#565, #538 F10): API'dagi vaqt bitta formatda — DRF `DateTimeField` bilan bir xil.

Avval qo'lda `isoformat()` `+00:00` (UTC) berardi, DRF serializer'lari esa `TIME_ZONE` bo'yicha
`+05:00` — bitta sahifada aralash vaqtlar. Endi hammasi `config.api.api_datetime` orqali.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path

import pytest
from rest_framework import serializers
from rest_framework.test import APIClient

from apps.chat.models import Announcement, ChatMessage
from config.api import api_datetime
from tests.accounts.factories import make_user
from tests.sections.factories import decide_membership, make_membership, make_section

APPS = Path(__file__).resolve().parents[1] / "apps"
DRF = serializers.DateTimeField()
TASHKENT = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?\+05:00$")


@pytest.mark.parametrize(
    "value",
    [
        datetime(2026, 12, 12, 7, 30, tzinfo=UTC),
        datetime(2026, 12, 12, 7, 30, 1, 123456, tzinfo=UTC),
    ],
)
def test_nfr_08_565_helper_matches_drf(value: datetime) -> None:
    assert api_datetime(value) == DRF.to_representation(value)
    assert TASHKENT.match(api_datetime(value) or "")
    assert api_datetime(None) is None


def test_nfr_08_565_no_manual_isoformat_in_apps() -> None:
    offenders = [
        f"{path.relative_to(APPS)}:{n}"
        for path in APPS.rglob("*.py")
        if "migrations" not in path.parts
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1)
        if ".isoformat()" in line
    ]
    assert offenders == [], "API vaqti `config.api.api_datetime` orqali bo'lsin"


@pytest.mark.django_db
def test_nfr_08_565_representative_endpoints_use_one_format() -> None:
    section = make_section()
    Announcement.objects.create(section=section, author=section.instructor, text="E'lon")
    student = decide_membership(make_membership(section=section, student=make_user())).student
    client = APIClient()
    client.force_authenticate(student)

    row = client.get("/api/me/announcements").json()["announcements"][0]
    assert TASHKENT.match(row["created_at"]), row
    assert TASHKENT.match(row["updated_at"]), row

    ChatMessage.objects.create(section=section, author=student, text="Salom")
    chat = client.get("/api/me/chat").json()
    messages = chat["messages"] if isinstance(chat, dict) else chat
    assert TASHKENT.match(messages[0]["created_at"]), messages[0]
