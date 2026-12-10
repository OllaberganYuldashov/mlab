"""NFR-01, NFR-06 (#543, #536 ARX-02): ASGI ostida PostgreSQL ulanishlari pool chegarasida.

Avval `CONN_MAX_AGE=60` bilan har parallel so'rov o'z thread'ida doimiy ulanish ochib, 60 s
yopmasdi: 30 parallel so'rov → 30 ta `idle` ulanish (3x yuklamada `too many clients` va 500).
Real PostgreSQL bilan.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _probe(requests: int, **env: str) -> dict[str, object]:
    result = subprocess.run(
        [sys.executable, "-m", "tests.db_pool_probe", str(requests)],
        cwd=BACKEND_DIR,
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    return dict(json.loads(result.stdout.strip().splitlines()[-1]))


def test_nfr_01_asgi_parallel_requests_stay_within_pool() -> None:
    outcome = _probe(30, DB_POOL_MIN_SIZE="1", DB_POOL_MAX_SIZE="4")
    assert outcome["statuses"] == [200]
    assert 1 <= int(str(outcome["connections"])) <= 4


def test_nfr_01_pool_settings() -> None:
    db = settings.DATABASES["default"]
    assert db["CONN_MAX_AGE"] == 0  # pool talabi; doimiy thread ulanishlari yo'q
    pool = db["OPTIONS"]["pool"]
    assert (pool["min_size"], pool["max_size"]) == (1, 10)
    assert db["CONN_HEALTH_CHECKS"] is True  # #435: pool uzilgan ulanishni bermaydi
    assert pool["timeout"] > 0


@pytest.mark.parametrize(
    ("min_size", "max_size"), [("0", "10"), ("5", "4"), ("x", "4"), ("1", "-1")]
)
def test_nfr_01_invalid_pool_size_fails_fast(min_size: str, max_size: str) -> None:
    from tests.test_nfr_16_settings_fail_fast import DEV_ENV, run_django

    env = {**DEV_ENV, "DB_POOL_MIN_SIZE": min_size, "DB_POOL_MAX_SIZE": max_size}
    result = run_django("config.settings.dev", env)
    assert result.returncode != 0
    assert "DB_POOL" in result.stderr
    assert ImproperlyConfigured.__name__ in result.stderr
