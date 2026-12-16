"""NFR-04 zondi (#318): talaba faolligidan o'qituvchi panelidagi plitkagacha kechikish.

O'qituvchi monitoring soketini ochadi, alohida "zond" talaba (yuklamadagi 100 talabadan tashqari,
`seed_loadtest --students 101`) faollik yuboradi; har safar o'z plitkasi soketga kelguncha vaqt
o'lchanadi. Locust yuklamasi bilan bir vaqtda ishlatiladi (`docs/learn/locust.md`).

    uv run python -m loadtest.ws_probe --base http://127.0.0.1:8000 --section 1 --samples 30

Chiqish kodi: p95 > 5 s yoki javobsiz namuna bo'lsa — 1.
"""

from __future__ import annotations

import argparse
import asyncio
import http.cookiejar
import json
import sys
import time
import urllib.request
from typing import Any

import websockets

from loadtest import scenario

NFR_04_LIMIT_S = 5.0


class _Http:
    """Bitta foydalanuvchining cookie'li HTTP mijozi (stdlib — qo'shimcha bog'liqliksiz)."""

    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def cookie(self, name: str) -> str:
        return next((c.value or "" for c in self.jar if c.name == name), "")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None) -> int:
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(  # noqa: S310 — manzilni operator beradi (lokal/staging)
            self.base + path, data=data, method=method
        )
        req.add_header("Content-Type", "application/json")
        req.add_header("X-CSRFToken", self.cookie("csrftoken"))
        with self.opener.open(req, timeout=10) as resp:
            return int(resp.status)

    def login(self, hemis_id: str) -> None:
        self.request("GET", scenario.CSRF)
        self.request("POST", scenario.LOGIN, scenario.login_body(hemis_id))


async def _wait_tile(ws: Any, topic: str, name: str, deadline: float) -> bool:
    while (left := deadline - time.perf_counter()) > 0:
        try:
            raw = await asyncio.wait_for(ws.recv(), timeout=left)
        except TimeoutError:
            return False
        if scenario.is_tile_for(json.loads(raw), topic, name):
            return True
    return False


async def probe(base: str, section: int, topic: str, student: int, samples: int) -> list[float]:
    teacher, pupil = _Http(base), _Http(base)
    await asyncio.to_thread(teacher.login, scenario.INSTRUCTOR_ID)
    await asyncio.to_thread(pupil.login, scenario.student_hemis_id(student))
    name = scenario.student_full_name(student)
    ws_url = base.replace("http", "ws", 1).rstrip("/") + scenario.monitoring_ws(section)
    headers = {"Cookie": f"sessionid={teacher.cookie('sessionid')}", "Origin": base}
    delays: list[float] = []
    async with websockets.connect(ws_url, additional_headers=headers) as ws:
        for i in range(samples):
            started = time.perf_counter()
            await asyncio.to_thread(
                pupil.request,
                "POST",
                scenario.lab_activity(topic),
                scenario.activity_body(ok=i % 2 == 0),
            )
            got = await _wait_tile(ws, topic, name, started + 2 * NFR_04_LIMIT_S)
            delays.append(time.perf_counter() - started if got else float("inf"))
            await asyncio.sleep(2.5)  # LAB_ACTIVITY_RATE 30/min ostida
    return delays


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--section", type=int, required=True)
    parser.add_argument("--topic", default=scenario.DEFAULT_TOPIC)
    parser.add_argument("--student", type=int, default=101)
    parser.add_argument("--samples", type=int, default=30)
    args = parser.parse_args(argv)
    delays = asyncio.run(probe(args.base, args.section, args.topic, args.student, args.samples))
    lost = sum(d == float("inf") for d in delays)
    got = [d for d in delays if d != float("inf")] or [float("inf")]
    p50, p95 = scenario.percentile(got, 50), scenario.percentile(got, 95)
    print(
        f"NFR-04: namuna={len(delays)} javobsiz={lost} "
        f"p50={p50:.3f}s p95={p95:.3f}s max={max(got):.3f}s"
    )
    return 0 if lost == 0 and p95 <= NFR_04_LIMIT_S else 1


if __name__ == "__main__":
    sys.exit(main())
