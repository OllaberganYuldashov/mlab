"""COM-07, COM-08 (#573): suhbatlar ro'yxati, o'qilmaganlar, mute, pin va "faqat menda o'chirish".

Suhbat kaliti (foydalanuvchiga nisbatan): `section`, `direct:<boshqa ishtirokchilar ID'lari>`,
`lab:<mavzu kodi>`. Holat faqat o'ziniki; moderatsiya (COM-02) o'zgarmaydi.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from django.core.cache import cache

from apps.accounts.models import Role, User
from apps.chat import realtime
from apps.chat.models import ChatMessage, ChatMessageHidden, ChatThreadState
from apps.courses.models import Topic
from apps.sections.models import Membership, MembershipStatus, Section
from tests.accounts.factories import make_user
from tests.sections.factories import decide_membership, make_membership, make_section

pytestmark = pytest.mark.django_db

ME = "/api/me/chat/threads"


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, dict[str, Any]]]:
    out: list[tuple[str, dict[str, Any]]] = []
    monkeypatch.setattr(realtime, "_safe_send", lambda group, event: out.append((group, event)))
    return out


def _member(section: Section | None = None) -> Membership:
    m = make_membership(section=section or make_section(), student=make_user())
    return decide_membership(m, MembershipStatus.APPROVED)


def _client(user: User | None) -> Any:
    from rest_framework.test import APIClient

    client = APIClient()
    if user is not None:
        client.force_authenticate(user)
    return client


def _say(user: User, text: str = "salom", **extra: Any) -> int:
    resp = _client(user).post("/api/me/chat", {"text": text, **extra}, format="json")
    assert resp.status_code == 201, resp.content
    return int(resp.json()["id"])


def _staff_say(section: Section, text: str = "e'tibor", **extra: Any) -> int:
    resp = _client(section.instructor).post(
        f"/api/sections/{section.pk}/chat", {"text": text, **extra}, format="json"
    )
    assert resp.status_code == 201, resp.content
    return int(resp.json()["id"])


def _lab_say(user: User, code: str, text: str = "izoh") -> int:
    resp = _client(user).post(f"/api/labs/{code}/comments", {"text": text}, format="json")
    assert resp.status_code == 201, resp.content
    return int(resp.json()["id"])


def _threads(user: User) -> dict[str, dict[str, Any]]:
    resp = _client(user).get(ME)
    assert resp.status_code == 200, resp.content
    return {t["key"]: t for t in resp.json()["threads"]}


@pytest.fixture
def room() -> tuple[Membership, Membership]:
    me = _member()
    peer = _member(me.section)
    Topic.objects.create(course=me.section.course, code="M01", title="T", order=1)
    return me, peer


def test_com_08_threads_list_last_message_and_unread(room: tuple[Membership, Membership]) -> None:
    me, peer = room
    section = me.section
    assert list(_threads(me.student)) == ["section"]  # bo'sh guruh chati doim bor
    _say(peer.student, "birinchi")
    last = _say(peer.student, "ikkinchi")
    _say(me.student, "o'zimniki")  # o'z xabarim o'qilmagan hisoblanmaydi
    dm = _staff_say(section, "shaxsiy", recipient_ids=[me.student.pk])
    lab = _lab_say(peer.student, "M01")
    threads = _threads(me.student)
    assert set(threads) == {"section", f"direct:{section.instructor_id}", "lab:M01"}
    assert threads["section"]["unread"] == 2
    assert threads["section"]["last_message"]["text"] == "o'zimniki"
    assert threads[f"direct:{section.instructor_id}"]["last_message"]["id"] == dm
    assert threads[f"direct:{section.instructor_id}"]["unread"] == 1
    assert threads[f"direct:{section.instructor_id}"]["peer_ids"] == [section.instructor_id]
    assert threads["lab:M01"]["last_message"]["id"] == lab
    assert threads["lab:M01"]["topic"] == "M01"
    assert all(not t["muted"] and not t["pinned"] for t in threads.values())
    # Boshqa talaba shaxsiy suhbatni ko'rmaydi.
    assert f"direct:{section.instructor_id}" not in _threads(peer.student)
    assert last < dm


def test_com_08_mark_read_is_monotonic(room: tuple[Membership, Membership]) -> None:
    me, peer = room
    first = _say(peer.student)
    second = _say(peer.student)
    client = _client(me.student)
    resp = client.put(f"{ME}/section", {"last_read_id": second}, format="json")
    assert resp.status_code == 200
    assert (resp.json()["last_read_id"], resp.json()["unread"]) == (second, 0)
    client.put(f"{ME}/section", {"last_read_id": first}, format="json")  # orqaga qaytmaydi
    assert _threads(me.student)["section"]["last_read_id"] == second
    _say(peer.student)
    assert _threads(me.student)["section"]["unread"] == 1
    # Kelajakdagi ID — mavjud eng katta ID gacha qisqartiriladi.
    client.put(f"{ME}/section", {"last_read_id": 10**12}, format="json")
    assert _threads(me.student)["section"]["last_read_id"] == ChatMessage.objects.latest("id").pk


def test_com_08_pin_and_mute(room: tuple[Membership, Membership]) -> None:
    me, peer = room
    instructor = me.section.instructor_id
    _staff_say(me.section, "dm", recipient_ids=[me.student.pk])
    _say(peer.student, "keyin")  # guruh chati eng yangi
    client = _client(me.student)
    key = f"direct:{instructor}"
    assert client.put(f"{ME}/{key}", {"pinned": True}, format="json").status_code == 200
    assert client.put(f"{ME}/section", {"muted": True}, format="json").json()["muted"] is True
    resp = client.get(ME).json()["threads"]
    assert next(t["key"] for t in resp) == key  # pin tepada
    section = next(t for t in resp if t["key"] == "section")
    assert (section["muted"], section["unread"]) == (True, 1)  # mute xabarni yashirmaydi
    history = client.get("/api/me/chat").json()["messages"]
    assert any(m["text"] == "keyin" for m in history)


def test_com_08_hide_only_for_me(room: tuple[Membership, Membership]) -> None:
    me, peer = room
    mid = _say(peer.student, "yashiraman")
    client = _client(me.student)
    assert client.post(f"/api/me/chat/messages/{mid}/hide").status_code == 204
    assert client.post(f"/api/me/chat/messages/{mid}/hide").status_code == 204  # idempotent
    assert all(m["id"] != mid for m in client.get("/api/me/chat").json()["messages"])
    assert _threads(me.student)["section"]["last_message"] is None
    assert _threads(me.student)["section"]["unread"] == 0
    # Boshqalarga ta'sir yo'q; moderatsiya o'zgarmaydi.
    assert any(m["id"] == mid for m in _client(peer.student).get("/api/me/chat").json()["messages"])
    assert ChatMessage.objects.get(pk=mid).deleted_at is None
    assert ChatMessageHidden.objects.filter(user=me.student).count() == 1


def test_com_08_hide_lab_comment(room: tuple[Membership, Membership]) -> None:
    me, peer = room
    mid = _lab_say(peer.student, "M01")
    client = _client(me.student)
    assert client.post(f"/api/me/chat/messages/{mid}/hide").status_code == 204
    assert all(m["id"] != mid for m in client.get("/api/labs/M01/comments").json()["messages"])
    assert "lab:M01" not in _threads(me.student)


def test_com_08_idor(room: tuple[Membership, Membership]) -> None:
    me, peer = room
    section = me.section
    secret = _staff_say(section, "faqat peer", recipient_ids=[peer.student.pk])
    other = _member()
    foreign = _say(other.student, "boshqa guruh")
    client = _client(me.student)
    assert client.post(f"/api/me/chat/messages/{secret}/hide").status_code == 404
    assert client.post(f"/api/me/chat/messages/{foreign}/hide").status_code == 404
    assert client.post("/api/me/chat/messages/999999/hide").status_code == 404
    outsider = other.student.pk
    for key, code in [
        (f"direct:{outsider}", 400),  # guruhdan tashqari
        (f"direct:{me.student.pk}", 400),  # o'zi
        (f"direct:{peer.student.pk},{section.instructor_id}", 400)
        if peer.student.pk > section.instructor_id
        else (f"direct:{section.instructor_id},{peer.student.pk}", 400),  # tartibsiz
        ("lab:ZZ9", 404),
        ("nimadir", 400),
    ]:
        resp = client.put(f"{ME}/{key}", {"pinned": True}, format="json")
        assert resp.status_code == code, (key, resp.content)
    assert ChatThreadState.objects.count() == 0
    # Xodim endpoint'i: begona o'qituvchi — 404, talaba — 403, mehmon — 401/403.
    staff_url = f"/api/sections/{section.pk}/chat/threads"
    assert _client(other.section.instructor).get(staff_url).status_code == 404
    assert _client(me.student).get(staff_url).status_code == 403
    assert _client(None).get(ME).status_code in (401, 403)
    assert _client(make_user(role=Role.STUDENT)).get(ME).status_code == 403  # a'zo emas


def test_com_08_staff_threads(room: tuple[Membership, Membership]) -> None:
    me, _peer = room
    section = me.section
    mid = _say(me.student, "ustoz, savol", recipient_ids=[section.instructor_id])
    client = _client(section.instructor)
    base = f"/api/sections/{section.pk}/chat/threads"
    threads = {t["key"]: t for t in client.get(base).json()["threads"]}
    key = f"direct:{me.student.pk}"
    assert threads[key]["unread"] == 1
    assert client.put(f"{base}/{key}", {"last_read_id": mid}, format="json").json()["unread"] == 0
    assert client.post(f"/api/sections/{section.pk}/chat/messages/{mid}/hide").status_code == 204
    assert key not in {t["key"] for t in client.get(base).json()["threads"]}


def test_com_08_query_count_is_constant(
    room: tuple[Membership, Membership], django_assert_max_num_queries: Any
) -> None:
    me, peer = room
    _say(peer.student)
    with django_assert_max_num_queries(12) as small:
        _client(me.student).get(ME)
    baseline = len(small.captured_queries)  # keyingi so'rovlar log'ni siljitmasidan oldin
    for i in range(2, 8):
        Topic.objects.create(course=me.section.course, code=f"M0{i}", title="T", order=i)
        _lab_say(peer.student, f"M0{i}")
        extra = _member(me.section)
        _staff_say(me.section, "dm", recipient_ids=[me.student.pk, extra.student.pk])
        _say(extra.student, "dm", recipient_ids=[me.student.pk])
        _client(me.student).put(f"{ME}/lab:M0{i}", {"pinned": True}, format="json")
    with django_assert_max_num_queries(baseline):
        threads = _client(me.student).get(ME).json()["threads"]
    assert len(threads) > 10


def test_com_08_ws_direct_event_has_thread_and_mute(
    room: tuple[Membership, Membership],
    sent: list[tuple[str, dict[str, Any]]],
    django_capture_on_commit_callbacks: Any,
) -> None:
    me, peer = room
    instructor = me.section.instructor
    _client(me.student).put(f"{ME}/direct:{instructor.pk}", {"muted": True}, format="json")
    sent.clear()
    with django_capture_on_commit_callbacks(execute=True):
        _staff_say(me.section, "dm", recipient_ids=[me.student.pk, peer.student.pk])
    events = {group: event for group, event in sent}
    mine = events[f"user-{me.student.pk}"]
    assert (mine["type"], mine["thread"], mine["muted"]) == (
        "chat.message",
        "direct:" + ",".join(str(i) for i in sorted([instructor.pk, peer.student.pk])),
        False,  # boshqa suhbat (o'qituvchi + peer) — mute qilinmagan
    )
    assert events[f"user-{instructor.pk}"]["thread"] == "direct:" + ",".join(
        str(i) for i in sorted([me.student.pk, peer.student.pk])
    )
    sent.clear()
    with django_capture_on_commit_callbacks(execute=True):
        _staff_say(me.section, "faqat menga", recipient_ids=[me.student.pk])
    mine = dict(sent)[f"user-{me.student.pk}"]
    assert (mine["thread"], mine["muted"]) == (f"direct:{instructor.pk}", True)
    assert mine["message"]["text"] == "faqat menga"  # mute xabarni o'chirmaydi


def test_com_08_ws_section_event_and_read_sync(
    room: tuple[Membership, Membership],
    sent: list[tuple[str, dict[str, Any]]],
    django_capture_on_commit_callbacks: Any,
) -> None:
    me, peer = room
    with django_capture_on_commit_callbacks(execute=True):
        mid = _say(peer.student)
        _lab_say(peer.student, "M01")
    threads = [e["thread"] for _g, e in sent if e["type"] == "chat.message"]
    assert set(threads) == {"section", "lab:M01"}
    sent.clear()
    with django_capture_on_commit_callbacks(execute=True):
        _client(me.student).put(f"{ME}/section", {"last_read_id": mid}, format="json")
        _client(me.student).post(f"/api/me/chat/messages/{mid}/hide")
    assert sent == [
        (f"user-{me.student.pk}", {"type": "chat.read", "thread": "section", "last_read_id": mid}),
        (f"user-{me.student.pk}", {"type": "chat.hidden", "message_id": mid}),
    ]
