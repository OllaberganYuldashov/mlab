"""AUTH-02, NFR-06 (#546, #535 S-03): umumiy login chegarasi to'g'ri parolni bloklamaydi.

Avval `over_rate()` umumiy chegara (600/min) oshganda parolni tekshirmasdan rad etardi: bir necha
IP'dan noto'g'ri loginlar butun platformada kirishni to'xtatardi. Endi umumiy hisoblagich faqat
xatolarni sanaydi va ogohlantiradi (log); Hemis ID bo'yicha alohida chegara (xato/soat) bor.
"""

from __future__ import annotations

import logging
from unittest import mock

import pytest
from django.core.cache import cache
from django.test import Client, override_settings

from apps.accounts import lockout
from apps.accounts.models import User
from tests.accounts.factories import make_user
from tests.accounts.test_auth_02_login import (  # noqa: F401  (fixture)
    PASSWORD,
    _login,
    csrf_client,
    student,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clear_cache() -> None:
    cache.clear()


def _ip(n: int) -> str:
    return f"10.0.{n}.1"


def test_auth_02_global_rate_does_not_block_valid_password(
    csrf_client: Client,  # noqa: F811
    student: User,  # noqa: F811
    caplog: pytest.LogCaptureFixture,
) -> None:
    # 7 IP'dan 610 noto'g'ri login (har IP o'z chegarasi ichida, Hemis ID'lar har xil).
    with caplog.at_level(logging.WARNING, logger="apps.accounts.lockout"):
        for i in range(610):
            response = _login(csrf_client, f"{i:012d}", "xato-parol", REMOTE_ADDR=_ip(i % 7))
            assert response.status_code == 400, i
        response = _login(csrf_client, student.hemis_id, PASSWORD, REMOTE_ADDR=_ip(99))
    assert response.status_code == 200
    events = [r for r in caplog.records if r.getMessage() == "auth.global_rate_exceeded"]
    assert len(events) == 1  # chegara oshgan oynada bir marta, har so'rovda emas
    assert events[0].limit == 600  # type: ignore[attr-defined]


def test_auth_02_global_counter_counts_only_failures() -> None:
    with override_settings(AUTH_LOGIN_GLOBAL_RATE="2/minute"):
        for _ in range(5):
            attempt = lockout.begin("123456789012", "10.0.0.1")
            lockout.succeeded("123456789012", "10.0.0.1")
            assert attempt.allowed
        assert lockout.global_failures() == 0
        lockout.failed("999999999999", "10.0.0.2", lockout.begin("999999999999", "10.0.0.2"))
        assert lockout.global_failures() == 1


def test_auth_02_hemis_id_limit_across_ips(
    csrf_client: Client,  # noqa: F811
    student: User,  # noqa: F811
) -> None:
    # Har IP'dan bittadan xato (Hemis ID + IP lockout'i ishlamaydi) — 30 xato/soat chegarasi.
    for i in range(30):
        assert _login(csrf_client, student.hemis_id, "xato", REMOTE_ADDR=_ip(i)).status_code == 400
    response = _login(csrf_client, student.hemis_id, PASSWORD, REMOTE_ADDR=_ip(200))
    assert response.status_code == 429
    detail = response.json()["detail"]
    assert response.json()["code"] == "hemis_id"
    assert "1 soat" in detail
    assert "15 daqiqa" not in detail
    assert "_auth_user_id" not in csrf_client.session
    # Boshqa Hemis ID'ga ta'sir yo'q.
    other = make_user(hemis_id="210987654321", password=PASSWORD)
    assert _login(csrf_client, other.hemis_id, PASSWORD, REMOTE_ADDR=_ip(201)).status_code == 200


def test_auth_02_hemis_id_limit_from_env() -> None:
    with override_settings(AUTH_LOGIN_HEMIS_ID_RATE="2/hour"):
        for i in range(2):
            lockout.failed("123456789012", _ip(i), lockout.begin("123456789012", _ip(i)))
        assert lockout.hemis_id_over_rate("123456789012")
        assert not lockout.hemis_id_over_rate("210987654321")


def test_auth_02_success_does_not_consume_hemis_id_limit(
    csrf_client: Client,  # noqa: F811
    student: User,  # noqa: F811
) -> None:
    with override_settings(AUTH_LOGIN_HEMIS_ID_RATE="3/hour"):
        for i in range(10):
            response = _login(csrf_client, student.hemis_id, PASSWORD, REMOTE_ADDR=_ip(i))
            assert response.status_code == 200, i


def test_auth_02_ip_rate_message_is_not_15_minutes(csrf_client: Client) -> None:  # noqa: F811
    with override_settings(AUTH_LOGIN_RATE="2/minute"):
        lockout.over_ip_rate("10.0.0.5")
        lockout.over_ip_rate("10.0.0.5")
        response = _login(csrf_client, "123456789012", PASSWORD, REMOTE_ADDR="10.0.0.5")
    assert response.status_code == 429
    assert "15 daqiqa" not in response.json()["detail"]
    assert "tarmoq" in response.json()["detail"]
    assert response.json()["code"] == "ip"


@pytest.mark.parametrize("value", ["30", "0/hour", "30/day", "abc/hour"])
def test_auth_02_hemis_id_rate_setting_validated(value: str) -> None:
    from django.core.exceptions import ImproperlyConfigured

    from config.settings.base import _validate_login_rate

    with pytest.raises(ImproperlyConfigured):
        _validate_login_rate("AUTH_LOGIN_HEMIS_ID_RATE", value)


# --- security-review (#546): Redis hisoblagichlari ---


def test_auth_02_counter_never_left_without_ttl() -> None:
    key = lockout._key("fail-id", "123456789012")
    full = cache.make_and_validate_key(key)
    client = cache._cache.get_client(full, write=True)  # type: ignore[attr-defined]
    client.set(full, 3)  # oldingi xato tufayli TTL'siz qolgan kalit
    assert lockout._incr(key, 3600) == 4
    assert 0 < client.ttl(full) <= 3600


def test_auth_02_refund_never_goes_negative_or_creates_key() -> None:
    key = lockout._key("fail-id", "123456789012")
    lockout.succeeded("123456789012", "10.0.0.1")  # kalit yo'q — yaratilmaydi
    assert cache.get(key) is None
    lockout._incr(key, 3600)
    lockout._refund(key)
    lockout._refund(key)
    assert cache.get(key) == 0


def test_auth_02_hemis_id_race_rejection_refunds_ip_attempt() -> None:
    # Poyga: chegara o'qishdan keyin to'ldi — parol tekshirilmaydi, IP urinishi qaytariladi.
    with override_settings(AUTH_LOGIN_HEMIS_ID_RATE="1/hour"):
        with mock.patch.object(lockout, "hemis_id_over_rate", return_value=False):
            lockout._incr(lockout._key("fail-id", "123456789012"), 3600)
            attempt = lockout.begin("123456789012", "10.0.0.1")
        assert (attempt.allowed, attempt.reason) == (False, "hemis_id")
        assert cache.get(lockout._key("fail", "123456789012", "10.0.0.1")) == 0
        assert cache.get(lockout._key("fail-id", "123456789012")) == 1
