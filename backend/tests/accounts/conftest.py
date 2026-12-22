"""Accounts testlari uchun umumiy fixture'lar (AUTH-02, NFR-08)."""

from __future__ import annotations

import pytest
from django.test import Client

from apps.accounts.models import User
from tests.accounts.factories import DEFAULT_PASSWORD, make_user


@pytest.fixture
def csrf_client() -> Client:
    client = Client(enforce_csrf_checks=True)
    client.get("/api/auth/csrf")
    return client


@pytest.fixture
def student() -> User:
    return make_user(hemis_id="123456789012", password=DEFAULT_PASSWORD)
