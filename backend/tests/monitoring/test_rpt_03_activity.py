"""RPT-03 (#312): faollik — kirish/chiqish, sessiya, onlayn vaqt, qurilma, IP, sahifa, paste."""

from __future__ import annotations

import hashlib
from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import pytest
from django.core.cache import cache
from django.test import Client
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.labs.models import LabEvent, LabEventKind
from apps.monitoring.activity import device_from_user_agent
from apps.monitoring.models import ActivityEvent, ActivityKind, UserSession
from apps.monitoring.tasks import purge_old_activity
from apps.sections.models import MembershipStatus, Section
from tests.accounts.factories import DEFAULT_PASSWORD, make_user
from tests.sections.factories import decide_membership, make_membership, make_section

pytestmark = pytest.mark.django_db

UA_ANDROID = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Mobile Safari/537.36"
)
UA_WINDOWS_EDGE = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0"
)


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _csrf_client() -> Client:
    client = Client(enforce_csrf_checks=True)
    client.get("/api/auth/csrf")
    return client


def _post(client: Client, url: str, data: dict[str, Any] | None = None, **extra: Any) -> Any:
    token = client.cookies["csrftoken"].value
    return client.post(
        url, data or {}, content_type="application/json", HTTP_X_CSRFTOKEN=token, **extra
    )


def _login(user: User, **extra: Any) -> Client:
    client = _csrf_client()
    res = _post(
        client,
        "/api/auth/login",
        {"hemis_id": user.hemis_id, "password": DEFAULT_PASSWORD},
        **extra,
    )
    assert res.status_code == 200, res.content
    return client


def _api(user: User | None) -> APIClient:
    client = APIClient()
    if user is not None:
        client.force_authenticate(user)
    return client


def _member(section: Section | None = None) -> User:
    m = make_membership(section=section or make_section(), student=make_user())
    decide_membership(m, MembershipStatus.APPROVED)
    return m.student


@pytest.mark.parametrize(
    ("ua", "expected"),
    [
        (UA_ANDROID, ("mobile", "Chrome", "Android")),
        (UA_WINDOWS_EDGE, ("desktop", "Edge", "Windows")),
        (
            "Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
            "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
            ("tablet", "Safari", "iOS"),
        ),
        (
            "Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0",
            ("desktop", "Firefox", "Linux"),
        ),
        ("", ("unknown", "", "")),
        ("x" * 5000, ("desktop", "", "")),
    ],
)
def test_rpt_03_device_from_user_agent(ua: str, expected: tuple[str, str, str]) -> None:
    assert device_from_user_agent(ua) == expected


def test_rpt_03_login_page_view_logout_session_lifecycle() -> None:
    student = make_user()
    client = _login(student, HTTP_USER_AGENT=UA_ANDROID, REMOTE_ADDR="10.1.2.3")

    session = UserSession.objects.get(user=student)
    raw_key = client.cookies["sessionid"].value
    # Sessiya kaliti (bearer credential) bazada ochiq saqlanmaydi — faqat xeshi
    assert session.session_key_hash == hashlib.sha256(raw_key.encode()).hexdigest()
    assert raw_key not in session.session_key_hash
    assert (session.ip, session.device, session.browser, session.os) == (
        "10.1.2.3",
        "mobile",
        "Chrome",
        "Android",
    )
    assert session.ended_at is None
    assert ActivityEvent.objects.filter(user=student, kind=ActivityKind.LOGIN).count() == 1

    # Sahifa ko'rish: so'rov satri va fragment saqlanmaydi; sessiya oxirgi faolligi yangilanadi
    five_min_ago = timezone.now() - timedelta(minutes=5)
    UserSession.objects.filter(pk=session.pk).update(
        started_at=five_min_ago, last_seen_at=five_min_ago
    )
    res = _post(client, "/api/me/activity", {"path": "/labs/M01?tab=2#cell-3"})
    assert res.status_code == 204
    event = ActivityEvent.objects.get(user=student, kind=ActivityKind.PAGE_VIEW)
    assert event.path == "/labs/M01"
    assert event.session_id == session.pk
    session.refresh_from_db()
    assert timezone.now() - session.last_seen_at < timedelta(seconds=30)

    res = _post(client, "/api/auth/logout")
    assert res.status_code == 204
    session.refresh_from_db()
    assert session.ended_at is not None
    logout = ActivityEvent.objects.get(user=student, kind=ActivityKind.LOGOUT)
    assert logout.session_id == session.pk


def test_rpt_03_page_view_redacts_secrets_and_validates_path() -> None:
    student = make_user()
    client = _api(student)
    assert client.post("/api/me/activity", {"path": "/join/abcDEF123secret"}, format="json")
    assert ActivityEvent.objects.get(user=student).path == "/join/[REDACTED]"
    for bad in ("labs/M01", "/" + "a" * 300, "/x\x00y", "/<script>", "https://evil.example/x"):
        res = client.post("/api/me/activity", {"path": bad}, format="json")
        assert res.status_code == 400, bad
    assert ActivityEvent.objects.filter(user=student).count() == 1
    assert _api(None).post("/api/me/activity", {"path": "/"}, format="json").status_code in (
        401,
        403,
    )


def test_rpt_03_session_created_lazily_for_existing_login() -> None:
    """Deploy'dan oldin kirgan foydalanuvchi: birinchi faollikda sessiya yozuvi yaratiladi."""
    student = make_user()
    client = _login(student)
    UserSession.objects.all().delete()
    ActivityEvent.objects.all().delete()
    assert _post(client, "/api/me/activity", {"path": "/"}).status_code == 204
    assert UserSession.objects.filter(user=student, ended_at__isnull=True).count() == 1


def test_rpt_03_activity_is_throttled(settings: Any) -> None:
    settings.ACTIVITY_EVENT_RATE = "2/min"
    student = make_user()
    client = _api(student)
    for _ in range(2):
        assert client.post("/api/me/activity", {"path": "/"}, format="json").status_code == 204
    assert client.post("/api/me/activity", {"path": "/"}, format="json").status_code == 429


def test_rpt_03_my_activity_shows_only_own_data() -> None:
    section = make_section()
    student = _member(section)
    other = _member(section)
    _login(student, HTTP_USER_AGENT=UA_WINDOWS_EDGE, REMOTE_ADDR="10.0.0.7")
    _login(other)
    from apps.courses.models import Topic

    topic = Topic.objects.create(course=section.course, code="M01", title="M01", order=1)
    LabEvent.objects.create(
        student=student, section=section, topic=topic, kind=LabEventKind.PASTE, size=42, cell="c1"
    )

    body = _api(student).get("/api/me/activity").json()
    assert len(body["sessions"]) == 1
    s = body["sessions"][0]
    assert (s["ip"], s["device"], s["browser"], s["os"]) == (
        "10.0.0.7",
        "desktop",
        "Edge",
        "Windows",
    )
    assert s["online_seconds"] >= 0
    assert [e["kind"] for e in body["events"]] == ["login"]
    assert body["pastes"] == [
        {"topic": "M01", "kind": "paste", "size": 42, "at": body["pastes"][0]["at"]}
    ]
    assert _api(None).get("/api/me/activity").status_code in (401, 403)


def test_rpt_03_student_activity_idor() -> None:
    section = make_section()
    student = _member(section)
    _login(student)
    instructor = section.instructor
    admin = make_user(role=Role.ADMIN, direction=None)
    other_instructor = make_section().instructor
    classmate = _member(section)
    outsider = _member()  # boshqa guruh talabasi

    path = f"/api/sections/{section.pk}/students/{student.pk}/activity"
    for viewer in (instructor, admin):
        res = _api(viewer).get(path)
        assert res.status_code == 200, viewer.role
        assert len(res.json()["sessions"]) == 1
    assert _api(other_instructor).get(path).status_code == 404
    assert _api(classmate).get(path).status_code == 403  # talaba roli — umuman ruxsat yo'q
    # Guruhga a'zo bo'lmagan talaba — 404 (o'z guruhi orqali begona talabani ko'rib bo'lmaydi)
    assert (
        _api(instructor)
        .get(f"/api/sections/{section.pk}/students/{outsider.pk}/activity")
        .status_code
        == 404
    )
    assert _api(None).get(path).status_code in (401, 403)


def test_rpt_03_purge_removes_data_older_than_retention(settings: Any) -> None:
    settings.ACTIVITY_RETENTION_DAYS = 365
    student = make_user()
    old = timezone.now() - timedelta(days=366)
    fresh = timezone.now() - timedelta(days=10)
    old_session = UserSession.objects.create(
        user=student, session_key_hash="a" * 64, started_at=old, last_seen_at=old
    )
    new_session = UserSession.objects.create(
        user=student, session_key_hash="b" * 64, started_at=fresh, last_seen_at=fresh
    )
    ActivityEvent.objects.create(user=student, session=old_session, kind=ActivityKind.LOGIN, at=old)
    ActivityEvent.objects.create(
        user=student, session=new_session, kind=ActivityKind.LOGIN, at=fresh
    )

    assert purge_old_activity() == {"sessions": 1, "events": 1, "active_times": 0}
    assert list(UserSession.objects.values_list("pk", flat=True)) == [new_session.pk]
    assert ActivityEvent.objects.count() == 1


def test_rpt_03_lab_heartbeat_touches_session() -> None:
    """MON-06 oqimidan qayta foydalanish: laboratoriya heartbeat'i sessiyani faol saqlaydi."""
    from apps.monitoring.activity import touch_session

    student = make_user()
    client = _login(student)
    session = UserSession.objects.get(user=student)
    stale = timezone.now() - timedelta(minutes=3)
    UserSession.objects.filter(pk=session.pk).update(started_at=stale, last_seen_at=stale)

    request = type("R", (), {})()
    request.session = type("S", (), {"session_key": client.cookies["sessionid"].value})()
    request.user = student
    request.META = {}
    touch_session(request)
    session.refresh_from_db()
    assert session.last_seen_at > stale


def test_rpt_03_repeated_page_view_is_deduplicated() -> None:
    student = make_user()
    client = _login(student)
    for _ in range(3):
        assert _post(client, "/api/me/activity", {"path": "/labs/M01"}).status_code == 204
    _post(client, "/api/me/activity", {"path": "/"})
    _post(client, "/api/me/activity", {"path": "/labs/M01"})
    paths = list(
        ActivityEvent.objects.filter(user=student, kind=ActivityKind.PAGE_VIEW)
        .order_by("id")
        .values_list("path", flat=True)
    )
    assert paths == ["/labs/M01", "/", "/labs/M01"]


def test_rpt_03_tracking_failure_never_breaks_login_or_logout() -> None:
    from unittest import mock

    student = make_user()
    with mock.patch(
        "apps.monitoring.activity.start_session", side_effect=RuntimeError("db hiccup")
    ):
        client = _login(student)
    with mock.patch("apps.monitoring.activity.end_session", side_effect=RuntimeError("x")):
        assert _post(client, "/api/auth/logout").status_code == 204
    assert _api(student).get("/api/auth/me").status_code == 200  # force_authenticate — tekshiruv
    assert UserSession.objects.filter(user=student).count() == 0


def test_rpt_03_pastes_exclude_tab_events() -> None:
    section = make_section()
    student = _member(section)
    from apps.courses.models import Topic

    topic = Topic.objects.create(course=section.course, code="M02", title="M02", order=2)
    for kind in (LabEventKind.PASTE, LabEventKind.TAB_HIDDEN):
        LabEvent.objects.create(
            student=student, section=section, topic=topic, kind=kind, size=1, cell="c"
        )
    body = (
        _api(section.instructor)
        .get(f"/api/sections/{section.pk}/students/{student.pk}/activity")
        .json()
    )
    assert [p["kind"] for p in body["pastes"]] == ["paste"]
