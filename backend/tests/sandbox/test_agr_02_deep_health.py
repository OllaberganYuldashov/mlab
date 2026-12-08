"""AGR-02, ADM-03 (#489): launcher `/healthz?deep=1` Docker daemon'ni tekshiradi.

Oddiy `/healthz` (liveness) Docker'ga tegmaydi; `deep=1` — `docker version` (≤ 2 s, 5 s kesh).
Worker va tizim holati sahifasi (`LauncherSandbox.health`) deep variantni ishlatadi.
Soxta `docker` CLI.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from apps.grading.sandbox import LauncherSandbox
from tests.sandbox.test_agr_03_launcher import Fake, _request, launcher_mod


@pytest.fixture
def fake(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Fake:
    return Fake(tmp_path, monkeypatch)


@pytest.fixture
def launcher(fake: Fake) -> Any:
    return launcher_mod.Launcher("mlab-sandbox:test", docker=str(fake.bin), wall_timeout=2)


# #490: launcher token talab qiladi; healthz (deep ham) tokensiz ishlashi kerak —
# shu fayldagi so'rovlar `Authorization` yubormaydi.
TOKEN = "t" * 43


@pytest.fixture
def server(launcher: Any) -> Iterator[str]:
    import threading

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), launcher_mod.make_handler(launcher, TOKEN))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()
        httpd.server_close()


def _versions(fake: Fake) -> list[list[str]]:
    return [c for c in fake.calls() if c[0] == "version"]


def test_agr_02_plain_healthz_does_not_touch_docker(server: str, fake: Fake) -> None:
    fake.mode("daemon")
    assert _request(server + "/healthz")[:2] == (200, {"status": "ok"})
    assert _versions(fake) == []


def test_agr_02_deep_healthz_ok(server: str, fake: Fake) -> None:
    status, body, _ = _request(server + "/healthz?deep=1")
    assert (status, body) == (200, {"status": "ok", "docker": "ok"})
    assert _versions(fake) == [["version", "--format", "{{.Server.Version}}"]]


def test_agr_02_deep_healthz_docker_down_is_503(server: str, fake: Fake) -> None:
    fake.mode("daemon")
    status, body, _ = _request(server + "/healthz?deep=1")
    assert (status, body) == (503, {"status": "error", "docker": "unavailable"})


def test_agr_02_deep_healthz_hanging_docker_answers_within_budget(server: str, fake: Fake) -> None:
    fake.mode("hang")
    started = time.monotonic()
    status, body, _ = _request(server + "/healthz?deep=1")
    assert status == 503
    assert body["docker"] == "unavailable"
    assert time.monotonic() - started < 3.0  # LauncherSandbox HEALTH_TIMEOUT = 3 s


def test_agr_02_deep_result_cached_against_probe_flood(server: str, fake: Fake) -> None:
    for _ in range(5):
        assert _request(server + "/healthz?deep=1")[0] == 200
    assert len(_versions(fake)) == 1


def test_agr_02_launcher_sandbox_health_uses_deep_check(server: str, fake: Fake) -> None:
    assert LauncherSandbox(server).health() is True
    assert len(_versions(fake)) == 1


def test_agr_02_launcher_sandbox_health_false_when_docker_down(server: str, fake: Fake) -> None:
    fake.mode("daemon")
    assert LauncherSandbox(server).health() is False
