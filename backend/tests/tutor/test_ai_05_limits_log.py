"""AI-05, AI-06, MON-02 (I4-14, #230): AI limitlari va murojaatlar logi.

- Talabaga kunlik limit (Asia/Tashkent kuni) va platformaning umumiy kunlik limiti; tugasa 429 va
  tushunarli xabar. Provayder javob bermasa (503) — urinish limitdan qaytariladi.
- Hisoblagich poyga holatiga chidamli: bir vaqtdagi so'rovlar limitdan oshirmaydi (real PostgreSQL).
- Har murojaat saqlanadi (savol, javob, rejim, vaqt); o'qituvchi faqat o'z guruhi talabasining
  logini ko'radi (begona — 404). Plitkada AI murojaatlari soni (MON-02).
"""

from __future__ import annotations

import threading
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from django.core.cache import cache
from django.db import connection

from apps.accounts.models import Role
from apps.monitoring.models import LiveStatus
from apps.tutor import quota
from apps.tutor.models import TutorQuota, TutorRequest
from apps.tutor.providers import AiUnavailable, fake
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import make_instructor, make_membership

pytestmark = pytest.mark.django_db

URL = "/api/labs/M01/tutor"


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.calls.clear()
    fake.responses.clear()
    yield
    fake.responses.clear()
    cache.clear()


def _ask(client: object, text: str = "Gradient nima?") -> object:
    return client.post(URL, {"question": text}, format="json")  # type: ignore[attr-defined]


def _log_url(section_id: int, student_id: int) -> str:
    return f"/api/sections/{section_id}/students/{student_id}/tutor-log"


# --- Kun chegarasi (clocks-and-time) ---------------------------------------------------------


def test_ai_05_day_is_tashkent_calendar_day() -> None:
    # 2026-12-04 19:30 UTC = 2026-12-05 00:30 Toshkent (UTC+5): yangi kun.
    assert str(quota.tashkent_day(datetime(2026, 12, 4, 19, 30, tzinfo=UTC))) == "2026-12-05"
    assert str(quota.tashkent_day(datetime(2026, 12, 4, 18, 59, tzinfo=UTC))) == "2026-12-04"


# --- Kunlik limit ----------------------------------------------------------------------------


def test_ai_05_student_daily_limit_then_429(settings: object) -> None:
    settings.AI_DAILY_LIMIT_PER_STUDENT = 2  # type: ignore[attr-defined]
    lab = _approved()
    client = _client(lab.student)
    first = _ask(client)
    assert first.status_code == 200  # type: ignore[attr-defined]
    assert first.json()["remaining"] == 1  # type: ignore[attr-defined]
    assert _ask(client).json()["remaining"] == 0  # type: ignore[attr-defined]
    third = _ask(client)
    assert third.status_code == 429  # type: ignore[attr-defined]
    body = third.json()  # type: ignore[attr-defined]
    assert body["code"] == "ai_daily_limit"
    assert "2" in body["detail"]  # limit qiymati xabarda
    assert len(fake.calls) == 2  # limitdan keyin provayder chaqirilmaydi
    # Boshqa talabaga ta'sir qilmaydi
    other = _approved()
    assert _ask(_client(other.student)).status_code == 200  # type: ignore[attr-defined]


def test_ai_05_limit_resets_next_tashkent_day(settings: object) -> None:
    settings.AI_DAILY_LIMIT_PER_STUDENT = 1  # type: ignore[attr-defined]
    lab = _approved()
    TutorQuota.objects.create(day=quota.tashkent_day(), student=lab.student, used=1)
    assert _ask(_client(lab.student)).status_code == 429  # type: ignore[attr-defined]
    # Kechagi hisoblagich bugungi limitga ta'sir qilmaydi
    TutorQuota.objects.all().delete()
    TutorQuota.objects.create(day="2000-01-01", student=lab.student, used=1)
    assert _ask(_client(lab.student)).status_code == 200  # type: ignore[attr-defined]


def test_ai_05_total_limit_message(settings: object) -> None:
    settings.AI_DAILY_LIMIT_TOTAL = 1  # type: ignore[attr-defined]
    first, second = _approved(), _approved()
    assert _ask(_client(first.student)).status_code == 200  # type: ignore[attr-defined]
    response = _ask(_client(second.student))
    assert response.status_code == 429  # type: ignore[attr-defined]
    assert response.json()["code"] == "ai_total_limit"  # type: ignore[attr-defined]
    assert len(fake.calls) == 1
    # Umumiy limit tugagani talabaning shaxsiy hisoblagichini yemaydi
    assert not TutorQuota.objects.filter(student=second.student, used__gt=0).exists()


def test_ai_05_provider_failure_does_not_consume_quota(settings: object) -> None:
    settings.AI_DAILY_LIMIT_PER_STUDENT = 1  # type: ignore[attr-defined]
    lab = _approved()
    client = _client(lab.student)
    fake.responses.append(AiUnavailable("timeout"))
    assert _ask(client).status_code == 503  # type: ignore[attr-defined]
    assert _ask(client).status_code == 200  # type: ignore[attr-defined]
    assert TutorQuota.objects.get(student=lab.student).used == 1
    assert TutorQuota.objects.get(student=None).used == 1


def test_ai_05_disabled_section_does_not_consume_quota() -> None:
    lab = _approved()
    lab.section.ai_enabled = False
    lab.section.save(update_fields=["ai_enabled"])
    assert _ask(_client(lab.student)).status_code == 403  # type: ignore[attr-defined]
    assert not TutorQuota.objects.exists()
    assert not TutorRequest.objects.exists()


# --- Poyga holati (real PostgreSQL, parallel ulanishlar) -------------------------------------


def _acquire(student_id: int) -> quota.Ticket | None:
    """Limit tugagan bo'lsa (qaysi biri farqsiz) — None (#558: ilovada ishlatilmagan `acquire`)."""
    try:
        return quota.check(student_id)
    except quota.Exhausted:
        return None


def _race(n: int, student_ids: list[int]) -> list[bool]:
    results: list[bool] = []
    lock = threading.Lock()
    barrier = threading.Barrier(n)

    def worker(student_id: int) -> None:
        try:
            barrier.wait()
            ok = _acquire(student_id) is not None
            with lock:
                results.append(ok)
        finally:
            connection.close()

    threads = [threading.Thread(target=worker, args=(sid,)) for sid in student_ids]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


@pytest.mark.django_db(transaction=True)
def test_ai_05_concurrent_requests_never_exceed_student_limit(settings: object) -> None:
    settings.AI_DAILY_LIMIT_PER_STUDENT = 3  # type: ignore[attr-defined]
    settings.AI_DAILY_LIMIT_TOTAL = 1000  # type: ignore[attr-defined]
    student = make_user()
    results = _race(10, [student.pk] * 10)
    assert results.count(True) == 3
    assert TutorQuota.objects.get(student=student).used == 3
    assert TutorQuota.objects.get(student=None).used == 3


@pytest.mark.django_db(transaction=True)
def test_ai_05_concurrent_requests_never_exceed_total_limit(settings: object) -> None:
    settings.AI_DAILY_LIMIT_PER_STUDENT = 5  # type: ignore[attr-defined]
    settings.AI_DAILY_LIMIT_TOTAL = 4  # type: ignore[attr-defined]
    students = [make_user().pk for _ in range(10)]
    results = _race(10, list(students))
    assert results.count(True) == 4
    assert TutorQuota.objects.get(student=None).used == 4
    # Rad etilganlarning shaxsiy hisoblagichi qaytarilgan
    assert sum(q.used for q in TutorQuota.objects.exclude(student=None)) == 4


def test_ai_05_release_never_goes_below_zero() -> None:
    student = make_user()
    ticket = _acquire(student.pk)
    assert ticket is not None
    quota.release(ticket)
    quota.release(ticket)
    assert TutorQuota.objects.get(student=student).used == 0
    assert TutorQuota.objects.get(student=None).used == 0


# --- Murojaatlar logi (AI-06) ----------------------------------------------------------------


def test_ai_06_each_request_is_saved_with_mode_and_outcome() -> None:
    lab = _approved()
    client = _client(lab.student)
    fake.responses.append("Gradient — hosila.")
    _ask(client, "Gradient nima?")
    fake.responses.append(AiUnavailable("upstream"))
    _ask(client, "Yana?")
    ok, failed = TutorRequest.objects.order_by("id")
    assert (ok.question, ok.answer, ok.outcome) == ("Gradient nima?", "Gradient — hosila.", "ok")
    assert ok.student_id == lab.student_id
    assert ok.section_id == lab.section_id
    assert ok.topic.code == "M01"
    assert ok.mode == "explain"  # #229 gacha — guruh chegarasi (AI-01; kurs default)
    assert ok.created_at is not None
    assert (failed.question, failed.answer, failed.outcome) == ("Yana?", "", "unavailable")


def test_mon_02_tile_counts_ai_requests() -> None:
    lab = _approved()
    client = _client(lab.student)
    _ask(client)
    _ask(client)
    status = LiveStatus.objects.get(student=lab.student, section=lab.section)
    assert status.ai_requests == 2
    tiles = (
        _client(lab.section.instructor)
        .get(f"/api/sections/{lab.section_id}/monitoring?topic=M01")
        .json()["tiles"]
    )
    assert tiles[0]["ai_requests"] == 2


def test_ai_06_instructor_sees_log_of_own_student_newest_first() -> None:
    lab = _approved()
    client = _client(lab.student)
    fake.responses.extend(["birinchi javob", "ikkinchi javob"])
    _ask(client, "birinchi")
    _ask(client, "ikkinchi")
    response = _client(lab.section.instructor).get(_log_url(lab.section_id, lab.student_id))
    assert response.status_code == 200
    items = response.json()["results"]
    assert [i["question"] for i in items] == ["ikkinchi", "birinchi"]
    first = items[0]
    assert set(first) == {
        "id",
        "topic",
        "mode",
        "question",
        "answer",
        "outcome",
        "leak_score",
        "leak_blocked",
        "step_key",
        "help_level",
        "created_at",
    }
    assert first["topic"] == "M01"
    assert first["answer"] == "ikkinchi javob"


def test_ai_06_log_topic_filter_and_admin_access() -> None:
    lab = _approved()
    _ask(_client(lab.student))
    admin = make_user(role=Role.ADMIN, direction=None)
    url = _log_url(lab.section_id, lab.student_id)
    assert len(_client(admin).get(url).json()["results"]) == 1
    assert _client(admin).get(url + "?topic=M02").json()["results"] == []


def test_ai_06_log_idor_other_instructor_and_student_get_404_or_403() -> None:
    lab = _approved()
    _ask(_client(lab.student))
    url = _log_url(lab.section_id, lab.student_id)
    # Begona o'qituvchi — 404 (guruh borligi ham oshkor bo'lmaydi)
    assert _client(make_instructor()).get(url).status_code == 404
    # Talaba (hatto o'zi ham) — o'qituvchi endpoint'i emas
    assert _client(lab.student).get(url).status_code == 403
    from rest_framework.test import APIClient

    assert APIClient().get(url).status_code in (401, 403)


def test_ai_06_log_student_must_belong_to_section() -> None:
    lab = _approved()
    other = _approved()  # boshqa guruhdagi talaba
    _ask(_client(other.student))
    # O'z guruhi ID'si bilan begona talabani so'rash — 404
    url = _log_url(lab.section_id, other.student_id)
    assert _client(lab.section.instructor).get(url).status_code == 404
    # Boshqa guruh o'qituvchisi o'z talabasini ko'radi — lekin faqat o'z guruhidagi murojaatlarini
    own = _client(other.section.instructor).get(_log_url(other.section_id, other.student_id))
    assert len(own.json()["results"]) == 1


def test_ai_06_pending_member_log_is_404() -> None:
    lab = _approved()
    pending = make_membership(section=lab.section, student=make_user())
    url = _log_url(lab.section_id, pending.student_id)
    assert _client(lab.section.instructor).get(url).status_code == 404
