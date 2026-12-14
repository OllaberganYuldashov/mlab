"""AUTH-10, ACC-09, ADM-02 (#574): nazorat rejimidagi oyna paytida bitta faol sessiya.

Talabaning guruhida nazorat rejimidagi (`proctored`) kirish oynasi ochiq bo'lsa, yangi kirish
talabaning boshqa sessiyalarini bekor qiladi: eski cookie bilan so'rov 403 `not_authenticated`,
ochiq soketlar yopiladi, audit `session_replaced_proctored`. Boshqa paytda cheklov yo'q
(kompyuter xonasida joy almashish).
"""

from __future__ import annotations

import secrets
from datetime import timedelta
from typing import Any

import pytest
from asgiref.sync import async_to_sync, sync_to_async
from asgiref.testing import ApplicationCommunicator
from channels.auth import get_user as channels_get_user
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.sessions.backends.db import SessionStore
from django.core.cache import cache
from django.test import Client
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.audit.models import Action, AuditLog
from apps.courses.models import Topic
from apps.monitoring.activity import hash_session_key
from apps.monitoring.models import UserSession
from apps.sections.consumers import CLOSE_RECONNECT
from apps.sections.models import AccessWindow, Membership, MembershipStatus, WindowMode
from apps.sections.proctoring import proctored_window_open
from config.asgi import application
from tests.accounts.factories import make_user
from tests.sections.factories import decide_membership, make_membership

pytestmark = pytest.mark.django_db

PASSWORD = secrets.token_urlsafe(12)
ME = "/api/auth/me"


@pytest.fixture(autouse=True)
def _clear_cache() -> Any:
    cache.clear()  # login rate-limit va WS slotlari testlar orasida qolmasin
    yield
    cache.clear()


def _membership(status: str = MembershipStatus.APPROVED) -> Membership:
    membership = make_membership(student=make_user(password=PASSWORD))
    if status == MembershipStatus.PENDING:
        return membership
    return decide_membership(membership, status)


def _window(membership: Membership, code: str = "M01", **fields: Any) -> AccessWindow:
    topic, _ = Topic.objects.get_or_create(
        course=membership.section.course, code=code, defaults={"title": "T", "order": 1}
    )
    fields.setdefault("mode", WindowMode.OPEN_NOW)
    fields.setdefault("opens_at", timezone.now() - timedelta(minutes=1))
    return AccessWindow.objects.create(section=membership.section, topic=topic, **fields)


def _login(user: User) -> Client:
    client = Client(enforce_csrf_checks=True)
    client.get("/api/auth/csrf")
    token = client.cookies["csrftoken"].value
    response = client.post(
        "/api/auth/login",
        {"hemis_id": user.hemis_id, "password": PASSWORD},
        content_type="application/json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert response.status_code == 200, response.content
    return client


def _replaced_count(user: User) -> int:
    return AuditLog.objects.filter(
        action=Action.SESSION_REPLACED_PROCTORED, target_id=str(user.pk)
    ).count()


# --- Nazorat oynasi ochiq: yangi kirish eskisini bekor qiladi ---


def test_auth_10_second_login_during_proctored_window_ends_first_session() -> None:
    membership = _membership()
    _window(membership, proctored=True)
    student = membership.student

    first = _login(student)
    assert first.get(ME).status_code == 200
    second = _login(student)

    old = first.get(ME)
    assert old.status_code == 403
    assert old.json()["code"] == "not_authenticated"
    assert second.get(ME).status_code == 200
    assert _replaced_count(student) == 2  # har kirish oyna paytida qayd qilinadi


def test_auth_10_audit_has_section_and_masked_ip_but_no_session_key() -> None:
    membership = _membership()
    window = _window(membership, proctored=True)
    client = _login(membership.student)

    entry = AuditLog.objects.get(action=Action.SESSION_REPLACED_PROCTORED)
    assert entry.actor_id == membership.student_id
    assert entry.after["section"] == membership.section_id
    assert entry.after["topic"] == window.topic_id
    assert "ip" in entry.after
    session_key = client.cookies["sessionid"].value
    assert session_key not in str(entry.after)  # sessiya kaliti — bearer credential


def test_auth_10_two_sessions_before_window_survive_until_next_login() -> None:
    # Tanlov (PR): oyna ochilganda emas, oyna paytidagi keyingi kirishda qolganlari yopiladi.
    membership = _membership()
    student = membership.student
    home, lab = _login(student), _login(student)
    _window(membership, proctored=True)
    assert home.get(ME).status_code == 200
    assert lab.get(ME).status_code == 200

    exam = _login(student)

    assert home.get(ME).status_code == 403
    assert lab.get(ME).status_code == 403
    assert exam.get(ME).status_code == 200


@pytest.mark.django_db(transaction=True)  # Channels get_user boshqa oqimda DB'ga ulanadi
def test_auth_10_old_session_is_anonymous_for_websocket_auth() -> None:
    membership = _membership()
    _window(membership, proctored=True)
    first = _login(membership.student)
    old_key = first.cookies["sessionid"].value
    _login(membership.student)

    user = async_to_sync(channels_get_user)({"session": SessionStore(session_key=old_key)})

    assert not user.is_authenticated


def test_auth_10_new_session_keeps_activity_session_link() -> None:
    # RPT-03: login'da yozilgan faollik sessiyasi (kalit xeshi) yangi sessiya bilan bog'liq qoladi.
    membership = _membership()
    _window(membership, proctored=True)
    client = _login(membership.student)

    key = client.cookies["sessionid"].value
    assert UserSession.objects.filter(session_key_hash=hash_session_key(key)).exists()
    assert client.get(ME).status_code == 200


# --- Cheklov yo'q holatlar ---


@pytest.mark.parametrize(
    "window_fields",
    [
        None,  # oyna yo'q
        {"proctored": False},  # ochiq, lekin nazoratsiz
        {"proctored": True, "mode": WindowMode.CLOSED, "opens_at": None},
        {  # nazorat rejimi, lekin hali ochilmagan
            "proctored": True,
            "mode": WindowMode.SCHEDULED,
            "opens_at": timezone.now() + timedelta(hours=1),
            "closes_at": timezone.now() + timedelta(hours=2),
        },
        {  # nazorat rejimi, lekin tugagan
            "proctored": True,
            "mode": WindowMode.SCHEDULED,
            "opens_at": timezone.now() - timedelta(hours=2),
            "closes_at": timezone.now() - timedelta(hours=1),
        },
    ],
)
def test_auth_10_without_open_proctored_window_both_sessions_work(
    window_fields: dict[str, Any] | None,
) -> None:
    membership = _membership()
    if window_fields is not None:
        _window(membership, **window_fields)

    first, second = _login(membership.student), _login(membership.student)

    assert first.get(ME).status_code == 200
    assert second.get(ME).status_code == 200
    assert _replaced_count(membership.student) == 0


def test_auth_10_other_sections_proctored_window_does_not_apply() -> None:
    mine = _membership()
    other = _membership()
    _window(other, proctored=True)

    first, second = _login(mine.student), _login(mine.student)

    assert first.get(ME).status_code == 200
    assert second.get(ME).status_code == 200


@pytest.mark.parametrize("status", [MembershipStatus.PENDING, MembershipStatus.REJECTED])
def test_auth_10_not_approved_membership_does_not_apply(status: str) -> None:
    membership = _membership(status)
    _window(membership, proctored=True)

    first, second = _login(membership.student), _login(membership.student)

    assert first.get(ME).status_code == 200
    assert second.get(ME).status_code == 200


def test_auth_10_instructor_is_not_limited_by_own_proctored_window() -> None:
    membership = _membership()
    _window(membership, proctored=True)
    instructor = membership.section.instructor
    instructor.set_password(PASSWORD)
    instructor.save()

    first, second = _login(instructor), _login(instructor)

    assert first.get(ME).status_code == 200
    assert second.get(ME).status_code == 200
    assert instructor.role == Role.INSTRUCTOR


def test_auth_10_proctored_window_open_helper() -> None:
    membership = _membership()
    assert proctored_window_open(membership.student, timezone.now()) is None
    window = _window(membership, proctored=True)
    assert proctored_window_open(membership.student, timezone.now()) == window
    later = timezone.now() + timedelta(days=1)
    window.mode, window.closes_at = WindowMode.SCHEDULED, timezone.now() + timedelta(hours=1)
    window.save()
    assert proctored_window_open(membership.student, later) is None


# --- Mavjud sessiyalar deploy'da buzilmaydi ---


def test_auth_10_epoch_zero_keeps_django_session_hash() -> None:
    user = make_user()
    assert user.session_epoch == 0
    # Migratsiyadan oldingi sessiyalar xeshi o'zgarmaydi (hamma qayta kirishga majbur emas).
    django_hash = AbstractBaseUser._get_session_auth_hash(user)  # type: ignore[attr-defined]
    assert user.get_session_auth_hash() == django_hash
    user.session_epoch = 1
    assert user.get_session_auth_hash() != django_hash


# --- Soketlar ---


def _ws(user: Any) -> ApplicationCommunicator:
    return ApplicationCommunicator(  # type: ignore[no-untyped-call]
        application,
        {
            "type": "websocket",
            "path": "/ws/student",
            "headers": [(b"host", b"localhost"), (b"origin", b"http://localhost")],
            "subprotocols": [],
            "user": user,
        },
    )


@pytest.mark.django_db(transaction=True)
def test_auth_10_proctored_login_closes_open_student_sockets() -> None:
    membership = _membership()
    _window(membership, proctored=True)
    student = membership.student

    async def scenario() -> int:
        comm = _ws(student)
        await comm.send_input({"type": "websocket.connect"})  # type: ignore[no-untyped-call]
        reply = await comm.receive_output(timeout=3)  # type: ignore[no-untyped-call]
        assert reply["type"] == "websocket.accept"
        await sync_to_async(_login)(student)
        while True:
            out: dict[str, Any] = await comm.receive_output(timeout=5)  # type: ignore[no-untyped-call]
            if out["type"] == "websocket.close":
                return int(out["code"])

    assert async_to_sync(scenario)() == CLOSE_RECONNECT
