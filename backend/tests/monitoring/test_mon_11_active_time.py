"""MON-11 (#726): faol vaqt — faqat faol oraliqlar, uzilish va kunlik chegara, saqlash, IDOR."""

from __future__ import annotations

import threading
from collections.abc import Iterator
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from django.core.cache import cache
from django.db import IntegrityError, connection, transaction
from django.utils import timezone

from apps.courses.models import Topic
from apps.monitoring import active_time, presence
from apps.monitoring.models import ActiveTime, StudentPresence
from apps.monitoring.tasks import purge_old_activity
from apps.sections.models import Membership
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import decide_membership, make_membership

pytestmark = pytest.mark.django_db

ME = "/api/me/presence"
NOON = datetime(2026, 12, 22, 12, 0, tzinfo=ZoneInfo("Asia/Tashkent"))
CAP = int(active_time.DAILY_CAP.total_seconds())


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def lab() -> Membership:
    return _approved()


def _topic(lab: Membership) -> Topic:
    return Topic.objects.get(course=lab.section.course, code="M01")


def _beat(
    lab: Membership, at: float, *, active: bool = True, kind: str = "lab", start: datetime = NOON
) -> None:
    """Kun o'rtasidan `at` soniya o'tgandagi heartbeat."""
    presence.touch(
        lab.student_id,
        kind=kind,
        topic_id=None if kind == "other" else _topic(lab).pk,
        active_section=lab.section_id if active else None,
        now=start + timedelta(seconds=at),
    )


def _rows() -> dict[str, int]:
    return dict(ActiveTime.objects.values_list("kind", "seconds"))


def test_mon_11_active_heartbeats_add_up_in_one_row(lab: Membership) -> None:
    for at in (0, 25, 50, 75):
        _beat(lab, at)
    row = ActiveTime.objects.get()
    assert (row.student_id, row.section_id, row.topic_id) == (
        lab.student_id,
        lab.section_id,
        _topic(lab).pk,
    )
    assert (row.kind, row.day, row.seconds) == ("lab", NOON.date(), 75)


def test_mon_11_first_heartbeat_adds_nothing(lab: Membership) -> None:
    _beat(lab, 0)
    assert not ActiveTime.objects.exists()


def test_mon_11_inactive_interval_is_not_counted(lab: Membership) -> None:
    _beat(lab, 0)
    _beat(lab, 25)
    _beat(lab, 50, active=False)  # harakatsiz: 25..50 hisoblanmaydi
    _beat(lab, 75, active=False)
    _beat(lab, 100)
    assert _rows() == {"lab": 50}


def test_mon_11_hidden_tab_gap_longer_than_90_seconds_is_not_counted(lab: Membership) -> None:
    """Yashirin tab heartbeat yubormaydi: qaytganda o'tgan vaqt qo'shilmaydi."""
    _beat(lab, 0)
    _beat(lab, 91)
    assert _rows() == {}
    _beat(lab, 91 + 90)
    assert _rows() == {"lab": 90}


def test_mon_11_interval_belongs_to_previous_activity(lab: Membership) -> None:
    _beat(lab, 0, kind="lecture")
    _beat(lab, 20, kind="lab")
    _beat(lab, 50, kind="other")
    _beat(lab, 60, kind="other")
    _beat(lab, 75, kind="other")
    assert _rows() == {"lecture": 20, "lab": 30, "other": 25}
    assert ActiveTime.objects.get(kind="other").topic_id is None


def test_mon_11_daily_total_is_capped_across_activities(lab: Membership) -> None:
    ActiveTime.objects.create(
        student=lab.student,
        section=lab.section,
        topic=_topic(lab),
        kind="lecture",
        day=NOON.date(),
        seconds=CAP - 30,
    )
    for at in (0, 25, 50, 75):
        _beat(lab, at)
    assert _rows() == {"lecture": CAP - 30, "lab": 30}
    # Ertasi kuni sanoq yangidan
    for at in (0, 25):
        _beat(lab, at, start=NOON + timedelta(days=1))
    assert ActiveTime.objects.get(day=NOON.date() + timedelta(days=1)).seconds == 25


def test_mon_11_day_is_tashkent_day(lab: Membership) -> None:
    late = datetime(2026, 12, 22, 23, 30, tzinfo=ZoneInfo("UTC"))  # Toshkentda 04:30, 23-dekabr
    _beat(lab, 0, start=late)
    _beat(lab, 25, start=late)
    assert ActiveTime.objects.get().day.isoformat() == "2026-12-23"


def test_mon_11_clock_going_back_adds_nothing(lab: Membership) -> None:
    _beat(lab, 50)
    _beat(lab, 25)
    assert not ActiveTime.objects.exists()


# --- API -----------------------------------------------------------------------------------------


def _post(lab: Membership, **body: Any) -> int:
    payload = {"kind": "lab", "topic": "M01", **body}
    return int(_client(lab.student).post(ME, payload, format="json").status_code)


def _age(seconds: int) -> None:
    StudentPresence.objects.update(last_seen=timezone.now() - timedelta(seconds=seconds))


def test_mon_11_api_counts_only_explicit_active_flag(lab: Membership) -> None:
    assert _post(lab) == 204
    _age(30)
    assert _post(lab) == 204  # eski brauzer kodi: bayroq yo'q — yig'ilmaydi
    assert not ActiveTime.objects.exists()
    _age(30)
    assert _post(lab, active=True) == 204
    assert 30 <= ActiveTime.objects.get().seconds <= 32
    assert _post(lab, active="balki") == 400


def test_mon_11_body_cannot_write_for_another_student_or_set_seconds(lab: Membership) -> None:
    mate = decide_membership(make_membership(section=lab.section, student=make_user()))
    _post(lab)
    _age(30)
    assert _post(lab, active=True, student=mate.student_id, seconds=9_999) == 204
    row = ActiveTime.objects.get()
    assert row.student_id == lab.student_id
    assert row.seconds < 60


def test_mon_11_my_data_shows_own_rows_only(lab: Membership) -> None:
    mate = decide_membership(make_membership(section=lab.section, student=make_user()))
    for member, seconds in ((lab, 120), (mate, 777)):
        ActiveTime.objects.create(
            student=member.student,
            section=lab.section,
            topic=_topic(lab),
            kind="lab",
            day=NOON.date(),
            seconds=seconds,
        )
    body = _client(lab.student).get("/api/me/data").json()
    assert body["activity"]["active_time"] == {
        "total": 1,
        "items": [{"day": "2026-12-22", "topic": "M01", "kind": "lab", "seconds": 120}],
    }


# --- saqlash va DB -------------------------------------------------------------------------------


def test_mon_11_purge_removes_old_days(lab: Membership, settings: Any) -> None:
    settings.ACTIVITY_RETENTION_DAYS = 365
    today = timezone.localdate()
    for days in (10, 366):
        ActiveTime.objects.create(
            student=lab.student,
            section=lab.section,
            kind="other",
            day=today - timedelta(days=days),
            seconds=5,
        )
    assert purge_old_activity()["active_times"] == 1
    assert ActiveTime.objects.get().day == today - timedelta(days=10)


@pytest.mark.parametrize(
    "bad", [{"seconds": 0}, {"seconds": 86_401}, {"kind": "game"}, {"kind": "lab"}, {}]
)
def test_mon_11_db_constraints(lab: Membership, bad: dict[str, Any]) -> None:
    """`{}` — mavzusiz ikkinchi qator: NULL mavzu ham unikal (`nulls_distinct=False`)."""
    row: dict[str, Any] = {
        "student": lab.student,
        "section": lab.section,
        "kind": "other",
        "day": NOON.date(),
        "seconds": 5,
    }
    ActiveTime.objects.create(**row)
    with pytest.raises(IntegrityError), transaction.atomic():
        ActiveTime.objects.create(**{**row, **bad})


@pytest.mark.django_db(transaction=True)
def test_mon_11_parallel_tabs_do_not_count_time_twice() -> None:
    lab = _approved()
    _beat(lab, 0)
    barrier = threading.Barrier(4)

    def tab() -> None:
        try:
            barrier.wait(timeout=5)
            _beat(lab, 30)
        finally:
            connection.close()

    threads = [threading.Thread(target=tab) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert _rows() == {"lab": 30}
