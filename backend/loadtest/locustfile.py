"""#318 Locust ssenariysi (NFR-01, NFR-03, NFR-05): 100 talaba + o'qituvchi monitoring paneli.

Ishga tushirish va natijani o'qish — `docs/learn/locust.md`. Qisqasi:
    uv sync --group load
    uv run python manage.py seed_loadtest --students 101   # 101-chisi — ws_probe uchun
    LOAD_SECTION_ID=<id> uv run locust -f loadtest/locustfile.py --headless \
        -u 101 -r 2 -t 6m -H http://127.0.0.1:8000 --csv /tmp/load

Talaba ID'lari tartib bilan beriladi (har virtual foydalanuvchi — alohida talaba): parallel
sessiyalar bir akkauntga tushsa AUTH-10/lockout natijani buzadi.
"""

from __future__ import annotations

import itertools
import os
import random
import threading
import time
from typing import Any

from locust import HttpUser, between, events, task

from loadtest import scenario

TOPIC = os.environ.get("LOAD_TOPIC", scenario.DEFAULT_TOPIC)
SECTION_ID = int(os.environ.get("LOAD_SECTION_ID", "0"))
SUBMIT_TIMEOUT = float(os.environ.get("LOAD_SUBMIT_TIMEOUT", "60"))

_next_student = itertools.count(1)
_lock = threading.Lock()


def _take_student_index() -> int:
    with _lock:
        return next(_next_student)


class _Session(HttpUser):
    abstract = True

    def login(self, hemis_id: str) -> None:
        self.client.get(scenario.CSRF, name="auth/csrf")
        token = self.client.cookies.get("csrftoken") or ""
        self.client.headers["X-CSRFToken"] = token
        with self.client.post(
            scenario.LOGIN,
            json=scenario.login_body(hemis_id),
            name="auth/login",
            catch_response=True,
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"login {hemis_id}: {resp.status_code}")
                self.stop()
                return
        # Login sessiya kalitini va CSRF tokenini yangilaydi.
        self.client.headers["X-CSRFToken"] = self.client.cookies.get("csrftoken") or token


class StudentUser(_Session):
    """Darsdagi talaba: ma'ruza va lab, avtosaqlash, faollik va bitta topshirish."""

    weight = 100
    wait_time = between(3, 8)

    def on_start(self) -> None:
        self.index = _take_student_index()
        self.version = 0
        self.edits = 0
        self.submitted = False
        self.login(scenario.student_hemis_id(self.index))
        self.client.get(scenario.ME, name="auth/me")
        self.client.get(scenario.TOPICS, name="course/topics")
        self.client.get(scenario.lecture(TOPIC), name="course/topics/[t]/lecture")
        self.client.get(scenario.lab_assignment(TOPIC), name="labs/[t]/assignment")
        work = self.client.get(scenario.lab_work(TOPIC), name="labs/[t]/work GET")
        if work.ok:
            self.version = int(work.json().get("version") or 0)

    @task(6)
    def autosave(self) -> None:
        self.edits += 1
        with self.client.put(
            scenario.lab_work(TOPIC),
            json=scenario.notebook_body(self.version, self.edits),
            name="labs/[t]/work PUT",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                self.version = int(resp.json()["version"])
            elif resp.status_code == 409:  # boshqa tab — server versiyasini olamiz
                self.version = int((resp.json().get("work") or {}).get("version") or 0)
                resp.success()

    @task(6)
    def heartbeat(self) -> None:
        self.client.post(
            scenario.lab_activity(TOPIC),
            json=scenario.activity_body(ok=random.random() < 0.3),  # noqa: S311 — yuklama, kripto emas
            name="labs/[t]/activity",
        )

    @task(2)
    def browse(self) -> None:
        path, name = random.choice(  # noqa: S311
            [
                (scenario.LAB_PROGRESS, "me/labs/progress"),
                (scenario.SCORE, "me/score"),
                (scenario.TOPICS, "course/topics"),
                (scenario.lab_submissions(TOPIC), "labs/[t]/submissions GET"),
            ]
        )
        self.client.get(path, name=name)

    @task(1)
    def submit(self) -> None:
        if self.submitted:  # NFR-03: bitta talaba — bitta tekshiruv
            return
        self.submitted = True
        resp = self.client.post(
            scenario.lab_submissions(TOPIC),
            json=scenario.submit_body(),
            name="labs/[t]/submissions POST",
        )
        if resp.status_code != 202:
            return
        self._wait_result(int(resp.json()["id"]))

    def _wait_result(self, submission_id: int) -> None:
        """NFR-03: navbatga qo'yishdan yakuniy holatgacha vaqt — alohida "SUBMIT" qatori."""
        started = time.perf_counter()
        status = ""
        while time.perf_counter() - started < SUBMIT_TIMEOUT:
            time.sleep(1)
            r = self.client.get(scenario.submission(submission_id), name="submissions/[id]")
            status = r.json().get("status", "") if r.ok else ""
            if status in scenario.FINAL_STATUSES:
                break
        elapsed_ms = (time.perf_counter() - started) * 1000
        events.request.fire(  # type: ignore[no-untyped-call,unused-ignore]
            request_type="SUBMIT",
            name="navbat→natija (NFR-03)",
            response_time=elapsed_ms,
            response_length=0,
            exception=None
            if status in scenario.FINAL_STATUSES
            else TimeoutError(f"{SUBMIT_TIMEOUT:.0f} s ichida natija yo'q"),
            context={},
        )


class InstructorUser(_Session):
    """Monitoring panelini ochib turgan o'qituvchi (WS'siz zaxira yo'li — HTTP snapshot)."""

    weight = 1
    fixed_count = 1
    wait_time = between(5, 5)

    def on_start(self) -> None:
        if not SECTION_ID:
            raise RuntimeError("LOAD_SECTION_ID kerak (seed_loadtest chiqishidagi section_id)")
        self.login(scenario.INSTRUCTOR_ID)

    @task
    def snapshot(self) -> None:
        self.client.get(
            scenario.section_monitoring(SECTION_ID),
            params={"topic": TOPIC},
            name="sections/[id]/monitoring",
        )


@events.quitting.add_listener
def _nfr_01_gate(environment: Any, **_: Any) -> None:
    """NFR-01: p95 ≤ 500 ms (SUBMIT qatoridan tashqari) — oshsa chiqish kodi 1."""
    stats = environment.stats
    worst = max(
        (
            (e.get_response_time_percentile(0.95), f"{e.method} {e.name}")
            for e in stats.entries.values()
            if e.method != "SUBMIT" and e.num_requests
        ),
        default=(0, ""),
    )
    # Locust o'zi har qanday xatoda 1 qaytaradi; NFR chegarasi bo'yicha aniq qaror shu yerda.
    environment.process_exit_code = int(worst[0] > 500 or stats.total.fail_ratio > 0.01)
