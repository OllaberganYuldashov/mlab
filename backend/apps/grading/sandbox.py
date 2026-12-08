"""Sandbox chaqiruvi interfeysi (ADR-0007; AGR-03, I3-06).

Worker sandbox'ni faqat shu interfeys orqali chaqiradi:
- `LauncherSandbox` — prod: `sandbox-launcher` xizmatiga `POST {SANDBOX_LAUNCHER_URL}/run`
  (Docker soketi faqat launcher'da; worker'da yo'q). So'rov va javob — `sandbox/runner.py`
  shartnomasi. `Authorization: Bearer {SANDBOX_LAUNCHER_TOKEN}` (#490); `/healthz` tokensiz.
- `FakeSandbox` — testlar: talaba kodini **bajarmaydi** (AGR-03), oldindan berilgan javobni
  qaytaradi.

`SandboxUnavailable` — faqat infratuzilma xatosi (launcher javob bermadi, 5xx, buzuq JSON):
qayta urinish mumkin. Talaba kodi xatosi bu emas — u runner javobida `code_error`.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections import deque
from http import HTTPStatus
from typing import Any, Protocol

from django.conf import settings

MAX_RESPONSE = 512_000  # bayt: runner natijasi 256 KB gacha (ADR-0007) + zaxira
# s: launcher eng ko'pi bilan `RESPONSE_BUDGET` (80 s: konteyner 60 s + oqimlar 10 s + `rm` 10 s,
# `sandbox/launcher.py`) da javob beradi + tarmoq zaxirasi. Kamroq bo'lsa cheksiz siklli kod
# `code_error` o'rniga `SandboxUnavailable` bo'lib 3 marta qayta ishga tushardi (#410).
# Celery `task_soft_time_limit` undan katta (`config/settings/base.py`; test tekshiradi).
LAUNCHER_TIMEOUT = 90
HEALTH_TIMEOUT = 3  # s: holat sahifasi launcher osilib qolsa ham tez javob beradi (ADM-03)


class SandboxUnavailable(RuntimeError):
    """Sandbox javob bermadi — infratuzilma xatosi (qayta urinish mumkin)."""


class SandboxBusy(SandboxUnavailable):
    """Launcher slotlari band (503 `busy`, #488): vaqtinchalik — urinish sanalmaydi."""


class Sandbox(Protocol):
    def run(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def health(self) -> bool: ...


class LauncherSandbox:
    def __init__(self, url: str, token: str = "") -> None:
        if not url.startswith(("http://", "https://")):
            raise SandboxUnavailable("SANDBOX_LAUNCHER_URL sozlanmagan")
        self.base = url.rstrip("/")
        self.url = self.base + "/run"
        # Holat sahifasi (`health`) tokensiz ishlaydi; `run` — faqat token bilan (#490).
        self.token = token.strip()

    def health(self) -> bool:
        """ADM-03: launcher `/healthz?deep=1` 200 qaytardimi — launcher va Docker daemon (#489).

        Xato ko'tarmaydi (holat sahifasi uchun).
        """
        request = urllib.request.Request(self.base + "/healthz?deep=1", method="GET")  # noqa: S310
        try:
            with urllib.request.urlopen(request, timeout=HEALTH_TIMEOUT) as response:  # noqa: S310
                return bool(response.status == 200)
        except urllib.error.HTTPError as exc:
            exc.close()
            return False
        except (urllib.error.URLError, TimeoutError, OSError):
            return False

    def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.token:  # launcher baribir 401 qaytaradi — so'rovsiz aniq sabab
            raise SandboxUnavailable("SANDBOX_LAUNCHER_TOKEN sozlanmagan")
        request = urllib.request.Request(  # noqa: S310 — sxema yuqorida tekshirilgan
            self.url,
            # UTF-8 (`ensure_ascii=False`): `\uXXXX` qochirish 200k belgilik kodni 2 MB dan
            # oshirib yuborardi (launcher 413 → `sandbox_unavailable`; #167). Juftsiz surrogat
            # (JSON'da ruxsat) `backslashreplace` bilan yana `\udXXX` escape bo'lib qoladi.
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8", "backslashreplace"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.token}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=LAUNCHER_TIMEOUT) as response:  # noqa: S310
                body = response.read(MAX_RESPONSE + 1)
        except urllib.error.HTTPError as exc:
            with exc:  # javob tanasi soketni ushlab turmasin
                busy = exc.code == HTTPStatus.SERVICE_UNAVAILABLE and _error_code(exc) == "busy"
            if busy:
                raise SandboxBusy("launcher: busy") from exc
            raise SandboxUnavailable(f"launcher: HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise SandboxUnavailable(f"launcher: {type(exc).__name__}") from exc
        if len(body) > MAX_RESPONSE:
            raise SandboxUnavailable("launcher: javob juda katta")
        try:
            data = json.loads(body)
        except ValueError as exc:
            raise SandboxUnavailable("launcher: buzuq JSON") from exc
        if not isinstance(data, dict):
            raise SandboxUnavailable("launcher: javob obyekt emas")
        return data


class FakeSandbox:
    """Testlar uchun: `responses` navbatidan oladi (dict — javob, Exception — ko'tariladi).

    Navbat bo'sh bo'lsa — barcha testlar o'tgan javob. Kod hech qachon bajarilmaydi.
    """

    def __init__(self) -> None:
        self.responses: deque[dict[str, Any] | Exception] = deque()
        self.calls: list[dict[str, Any]] = []

    def health(self) -> bool:
        return True

    def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.calls.append(payload)
        if self.responses:
            item = self.responses.popleft()
            if isinstance(item, Exception):
                raise item
            return item
        return {
            "status": "ok",
            "error": None,
            "stdout": "",
            "tests": [
                {
                    "step": t["step"],
                    "kind": t["kind"],
                    "name": "fake",
                    "passed": True,
                    "message": "",
                    "ms": 0,
                }
                for t in payload["tests"]
            ],
        }


fake = FakeSandbox()


def get_sandbox() -> Sandbox:
    if settings.SANDBOX_BACKEND == "fake":
        return fake
    return LauncherSandbox(str(settings.SANDBOX_LAUNCHER_URL), str(settings.SANDBOX_LAUNCHER_TOKEN))


def _error_code(exc: urllib.error.HTTPError) -> str | None:
    """Launcher xato javobidagi `error` (kichik JSON); o'qib bo'lmasa — None."""
    try:
        data = json.loads(exc.read(256))
    except (ValueError, OSError):
        return None
    return data.get("error") if isinstance(data, dict) else None
