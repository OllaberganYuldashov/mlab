"""#673 (COM-08, NFR-01): shaxsiy suhbatlar SQL'da guruhlanadi — o'qilgan qatorlar xabarlar
soniga emas, suhbatlar soniga bog'liq.

Avval `list_threads()` foydalanuvchining barcha shaxsiy xabarlarini o'qib, kalitni Python'da
hisoblardi; `unread_count()` ham shunday. Endi `ChatMessage.participants` (muallif + qabul
qiluvchilar, o'sish tartibida) bo'yicha `GROUP BY` va bitta `COUNT`.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from django.core.cache import cache
from django.db import connection
from django.db.backends.utils import CursorWrapper
from django.db.migrations.executor import MigrationExecutor

from apps.accounts.models import User
from apps.chat.models import ChatMessage, ChatMessageRecipient, MessageScope, participants_key
from apps.sections.models import Membership, MembershipStatus, Section
from tests.accounts.factories import make_user
from tests.sections.factories import decide_membership, make_membership, make_section

pytestmark = pytest.mark.django_db

ME = "/api/me/chat/threads"
MANY = 200


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def fetched(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """Bazadan qaytgan qatorlar soni (har `fetch*` chaqiruvi)."""
    rows: list[int] = []

    def counting(name: str) -> Any:
        def wrapper(self: CursorWrapper, *args: Any) -> Any:
            result = getattr(self.cursor, name)(*args)
            rows.append(1 if name == "fetchone" and result is not None else len(result or []))
            return result

        return wrapper

    for name in ("fetchone", "fetchmany", "fetchall"):
        monkeypatch.setattr(CursorWrapper, name, counting(name), raising=False)
    return rows


def _member(section: Section | None = None) -> Membership:
    m = make_membership(section=section or make_section(), student=make_user())
    return decide_membership(m, MembershipStatus.APPROVED)


def _client(user: User) -> Any:
    from rest_framework.test import APIClient

    client = APIClient()
    client.force_authenticate(user)
    return client


def _say(user: User, recipients: list[int]) -> int:
    resp = _client(user).post(
        "/api/me/chat", {"text": "dm", "recipient_ids": recipients}, format="json"
    )
    assert resp.status_code == 201, resp.content
    return int(resp.json()["id"])


def _flood(section: Section, author: User, recipients: list[User], count: int) -> None:
    """`count` ta shaxsiy xabar (API orqali yaratilgani bilan bir xil shakl, tez)."""
    key = participants_key([author.pk, *(u.pk for u in recipients)])
    messages = ChatMessage.objects.bulk_create(
        ChatMessage(
            section=section,
            author=author,
            scope=MessageScope.DIRECT,
            text=f"dm {i}",
            participants=key,
        )
        for i in range(count)
    )
    ChatMessageRecipient.objects.bulk_create(
        ChatMessageRecipient(message=m, user=u) for m in messages for u in recipients
    )


def test_com_08_673_api_stores_participants() -> None:
    me = _member()
    peer = _member(me.section)
    instructor = me.section.instructor
    mid = _say(me.student, [peer.student.pk, instructor.pk])
    group = _client(me.student).post("/api/me/chat", {"text": "hamma"}, format="json").json()
    expected = participants_key([me.student.pk, peer.student.pk, instructor.pk])
    assert ChatMessage.objects.get(pk=mid).participants == expected
    assert ChatMessage.objects.get(pk=group["id"]).participants == ""


def test_com_08_673_threads_rows_do_not_grow_with_messages(
    fetched: list[int], django_assert_max_num_queries: Any
) -> None:
    me = _member()
    peer = _member(me.section)
    third = _member(me.section)
    section = me.section
    _say(peer.student, [me.student.pk])  # API orqali — kalit view'da yoziladi
    _flood(section, peer.student, [me.student], MANY)
    _flood(section, me.student, [peer.student, third.student], MANY)
    _flood(section, third.student, [peer.student], 5)  # men ishtirok etmayman — ko'rinmaydi
    fetched.clear()  # sozlash (bulk_create RETURNING) hisoblanmaydi
    with django_assert_max_num_queries(12):
        resp = _client(me.student).get(ME)
    assert resp.status_code == 200
    threads = {t["key"]: t for t in resp.json()["threads"]}
    pair = f"direct:{peer.student.pk}"
    group = "direct:" + ",".join(str(i) for i in sorted([peer.student.pk, third.student.pk]))
    assert set(threads) == {"section", pair, group}
    assert threads[pair]["unread"] == MANY + 1
    assert threads[group]["unread"] == 0  # o'zimniki
    assert sum(fetched) < 50, f"{sum(fetched)} qator o'qildi — xabarlar soniga bog'liq"


def test_com_08_673_unread_count_is_one_count(fetched: list[int]) -> None:
    me = _member()
    peer = _member(me.section)
    _flood(me.section, peer.student, [me.student], MANY)
    last = ChatMessage.objects.order_by("-id").values_list("id", flat=True)[MANY // 2]
    fetched.clear()
    resp = _client(me.student).put(
        f"{ME}/direct:{peer.student.pk}", {"last_read_id": last}, format="json"
    )
    assert resp.status_code == 200, resp.content
    assert resp.json()["unread"] == MANY // 2
    assert sum(fetched) < 20, f"{sum(fetched)} qator o'qildi"


def test_com_08_673_participants_key_is_sorted_and_unique() -> None:
    assert participants_key([12, 3, 7, 3]) == "3,7,12"


def _migrate_to_latest() -> None:
    executor = MigrationExecutor(connection)
    executor.migrate(executor.loader.graph.leaf_nodes())


@pytest.mark.django_db(transaction=True)
def test_com_08_673_migration_backfills_and_reverses() -> None:
    _migrate_to_latest()
    me = _member()
    peer = _member(me.section)
    instructor = me.section.instructor
    executor = MigrationExecutor(connection)
    executor.migrate([("chat", "0005_thread_state_hidden")])  # orqaga: ustun olib tashlanadi
    old = executor.loader.project_state([("chat", "0005_thread_state_hidden")]).apps
    message_model = old.get_model("chat", "ChatMessage")
    recipient_model = old.get_model("chat", "ChatMessageRecipient")
    direct = message_model.objects.create(
        section_id=me.section_id, author_id=peer.student_id, scope="direct", text="eski"
    )
    for uid in (me.student_id, instructor.pk):
        recipient_model.objects.create(message_id=direct.pk, user_id=uid)
    group = message_model.objects.create(
        section_id=me.section_id, author_id=me.student_id, text="hamma"
    )
    executor.loader.build_graph()
    executor.migrate([("chat", "0007_message_participants_index")])
    _migrate_to_latest()
    assert ChatMessage.objects.get(pk=direct.pk).participants == participants_key(
        [peer.student_id, me.student_id, instructor.pk]
    )
    assert ChatMessage.objects.get(pk=group.pk).participants == ""
    threads = {t["key"]: t for t in _client(me.student).get(ME).json()["threads"]}
    peers = sorted([peer.student_id, instructor.pk])
    assert threads["direct:" + ",".join(map(str, peers))]["unread"] == 1
