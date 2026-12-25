"""#547 (AGR-03, AGR-04, NFR-03; S-06): runner butun topshiriqni umumiy vaqt byudjetida tugatadi.

Bitta topshiriq launcher slotini 60 s band qilmasin: osilib qoladigan test fayllari bilan ham
natija `budget` soniyada keladi, `timed_out` — ota o'lchagan belgi (worker cooldown uchun).

#630: vaqt chegaralari soxta soat bilan tekshiriladi — `runner.run` jarayon ichida, bola o'rniga
ssenariy (`_Sim`): `time.monotonic` va `select.select` runner modulida almashtiriladi, kutish soatni
aniq shuncha suradi. Shuning uchun "byudjetda to'xtadi" aniq tenglik bilan tekshiriladi (avval
`elapsed < 5` real vaqtda edi va CPU raqobatida yiqilardi). Haqiqiy subprocess testlari faqat
natija mazmunini tekshiradi (yuklamaga bog'liq emas).
"""

from __future__ import annotations

import contextlib
import importlib.util
import json
import os
import subprocess
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

from apps.grading.service import GRADING_BUDGET

RUNNER = Path(__file__).resolve().parents[3] / "sandbox" / "runner.py"

HANG = "def test_hang(ns, params):\n    while True:\n        pass\n"
# Test ichida `_Timeout` ni yutadigan talaba obyekti: har fayl `limit * n + GRACE` kutardi.
SWALLOW = "def test_swallow(ns, params):\n    ns['spin']()\n"
SPIN = (
    "def spin():\n"
    "    while True:\n"
    "        try:\n"
    "            while True:\n"
    "                pass\n"
    "        except BaseException:\n"
    "            pass\n"
)
OK = "def test_ok(ns, params):\n    assert ns['x'] == 1\n"
START = 1000.0


def _run(payload: dict[str, Any]) -> dict[str, Any]:
    """Haqiqiy runner (subprocess); real vaqt o'lchanmaydi (#630)."""
    proc = subprocess.run(
        [sys.executable, "-I", str(RUNNER)],
        input=json.dumps(payload).encode(),
        capture_output=True,
        timeout=60,
        check=False,
    )
    result: dict[str, Any] = json.loads(proc.stdout)
    return result


def _tests(*sources: tuple[str, str, str]) -> list[dict[str, str]]:
    return [{"step": step, "kind": kind, "source": src} for step, kind, src in sources]


# --- soxta soat bilan jarayon ichida (#630) ----------------------------------------------------


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_runner() -> ModuleType:
    return _load("mlab_sandbox_runner_630", RUNNER)


Reply = Callable[[dict[str, Any]], dict[str, Any]]
Step = tuple[
    float | None, Reply
]  # (necha soniyadan keyin javob; None — hech qachon, osilib qoladi)


def _code_ok(_: dict[str, Any]) -> dict[str, Any]:
    return {"status": "ok", "error": None}


def _rows(passed: bool, ms: int) -> Reply:
    def reply(msg: dict[str, Any]) -> dict[str, Any]:
        rows = [{"passed": passed, "message": "", "ms": ms} for _ in msg["names"]]
        return {"nonce": msg["nonce"], "rows": rows}

    return reply


class _Sim:
    """Soxta bola va soat: buyruqqa ssenariy bo'yicha javob; `select` soatni aniq suradi."""

    def __init__(self, script: list[Step]) -> None:
        self.now = START
        self.exit_code: int | None = None  # bola tugagan bo'lsa — `proc.poll()` qiymati
        self.preempt = 0.0  # ota `flush` dan keyin necha soniya ishlamay turadi
        self.script = list(script)
        self.pending: list[tuple[float, bytes]] = []
        self.received: list[dict[str, Any]] = []
        self.r, self.w = os.pipe()

    def monotonic(self) -> float:
        return self.now

    def receive(self, raw: bytes) -> None:
        msg = json.loads(raw)
        self.received.append(msg)
        delay, reply = self.script.pop(0)
        if delay is not None:
            line = (json.dumps(reply(msg)) + "\n").encode()
            self.pending.append((self.now + delay, line))

    def select(self, rlist: list[int], wlist: Any, xlist: Any, timeout: float) -> Any:
        due = sorted(p for p in self.pending if p[0] <= self.now + timeout)
        if due:
            at, line = due[0]
            self.pending.remove(due[0])
            self.now = max(self.now, at)
            os.write(self.w, line)
            return [self.r], [], []
        self.now += timeout
        return [], [], []

    def close(self) -> None:
        for fd in (self.r, self.w):
            with contextlib.suppress(OSError):
                os.close(fd)


@pytest.fixture
def fake() -> Iterator[Callable[[list[Step]], tuple[ModuleType, _Sim]]]:
    sims: list[_Sim] = []

    def make(script: list[Step]) -> tuple[ModuleType, _Sim]:
        runner = _load_runner()
        sim = _Sim(script)
        sims.append(sim)
        runner.time = SimpleNamespace(monotonic=sim.monotonic)  # type: ignore[attr-defined]
        runner.select = SimpleNamespace(select=sim.select)  # type: ignore[attr-defined]

        class _Stdin:
            def write(self, data: bytes) -> None:
                sim.receive(data)

            def flush(self) -> None:
                # Ota yuborgandan keyin CPU raqobatida kechikadi — bola esa allaqachon ishlayapti.
                sim.now += sim.preempt

        class FakeChild(runner._Child):  # type: ignore[name-defined,misc]
            """Jarayon ochmaydi (`_spawn`); `close` haqiqiy `killpg` chaqirmaydi."""

            def _spawn(self) -> None:
                self.proc = SimpleNamespace(stdin=_Stdin(), poll=lambda: sim.exit_code)
                self.out = None
                self.res = sim.r

            def _foreign_processes(self) -> bool:
                return False

            def close(self) -> None:
                pass

        runner._Child = FakeChild  # type: ignore[attr-defined]
        return runner, sim

    yield make
    for sim in sims:
        sim.close()


def _data(runner: ModuleType, tests: list[dict[str, str]], **fields: Any) -> dict[str, Any]:
    payload = {"code": "x = 1", "params": {}, "tests": tests, **fields}
    data: dict[str, Any] = runner._validate(payload)
    return data


def _hanging(runner: ModuleType, budget: int) -> dict[str, Any]:
    tests = _tests(
        ("a", "visible", OK),
        *[(f"h{i}", "visible", HANG) for i in range(6)],
        ("z", "hidden", OK),
    )
    return _data(runner, tests, time_limit=1, budget=budget)


def _hanging_script() -> list[Step]:
    # Haqiqiy bola: kod 0.25 s, OK fayl 0.25 s, har osilgan fayl `time_limit` (1 s) da alarm bilan
    # "o'tmadi" deb qaytadi.
    hang = [(1.0, _rows(False, 1000)) for _ in range(6)]
    return [(0.25, _code_ok), (0.25, _rows(True, 250)), *hang, (0.25, _rows(True, 250))]


def test_agr_03_547_hanging_test_files_stop_at_total_budget(fake: Any) -> None:
    runner, sim = fake(_hanging_script())

    result = runner.run(_hanging(runner, budget=3), runner._Child())

    assert sim.now - START == 3.0  # aniq byudjetda; byudjetsiz 6.75 s (pastdagi test)
    assert result["status"] == "code_error"
    assert result["error"] == "Vaqt tugadi (umumiy 3 s)"
    assert result["timed_out"] is True
    first, *rest = result["tests"]
    assert first["passed"] is True  # byudjetdan oldin tugagan fayl natijasi saqlanadi
    assert len(rest) == 7
    assert not any(row["passed"] for row in rest)
    assert rest[-1] == {**rest[-1], "name": "yashirin test 1", "message": "O'tmadi"}
    # Byudjet tugagach yangi fayl bolaga yuborilmaydi: kod + a + h0 + h1 + h2.
    assert len(sim.received) == 5


def test_agr_03_547_without_budget_pressure_all_files_run(fake: Any) -> None:
    """Taqqoslash: katta byudjetda xuddi shu topshiriq 6.75 s davom etadi va hammasi bajariladi."""
    runner, sim = fake(_hanging_script())

    result = runner.run(_hanging(runner, budget=55), runner._Child())

    assert sim.now - START == 6.75
    assert result["status"] == "ok"
    assert [row["passed"] for row in result["tests"]] == [True, *[False] * 6, True]


def test_agr_03_547_swallowed_test_timeout_bounded_by_budget(fake: Any) -> None:
    runner, sim = fake(
        [(0.25, _code_ok), (None, _code_ok)]
    )  # test fayli hech qachon javob bermaydi
    data = _data(runner, _tests(("s", "visible", SWALLOW)), time_limit=2, budget=3)

    result = runner.run(data, runner._Child())

    assert sim.now - START == 3.0  # `limit + GRACE` = 7 s emas
    assert result["status"] == "code_error"
    assert result["error"] == "Vaqt tugadi (umumiy 3 s)"
    assert result["timed_out"] is True


def test_agr_03_547_swallowed_without_budget_waits_limit_plus_grace(fake: Any) -> None:
    runner, sim = fake([(0.25, _code_ok), (None, _code_ok)])
    data = _data(runner, _tests(("s", "visible", SWALLOW)), time_limit=2, budget=55)

    result = runner.run(data, runner._Child())

    assert sim.now - START == 0.25 + 2 + runner.GRACE
    assert result["error"] == runner.CHANNEL_ERROR
    assert result["timed_out"] is True


def test_agr_03_547_silent_code_stops_at_budget_or_limit(fake: Any) -> None:
    runner, sim = fake([(None, _code_ok)])
    result = runner.run(_data(runner, [], time_limit=10, budget=3), runner._Child())
    assert (sim.now - START, result["error"]) == (3.0, "Vaqt tugadi (umumiy 3 s)")

    runner, sim = fake([(None, _code_ok)])
    result = runner.run(_data(runner, [], time_limit=1, budget=25), runner._Child())
    assert (sim.now - START, result["error"]) == (1 + runner.GRACE, "Vaqt tugadi (1 s)")
    assert result["timed_out"] is True


@pytest.mark.parametrize(("took", "timed_out"), [(0.75, False), (1.0, True)])
def test_agr_03_547_parent_measures_file_time(fake: Any, took: float, timed_out: bool) -> None:
    """Bola "o'tdi" desa ham ota o'lchaydi: `limit` ga yetsa — `timed_out` (cooldown uchun)."""
    runner, _ = fake([(0.25, _code_ok), (took, _rows(True, 0))])
    data = _data(runner, _tests(("a", "visible", OK)), time_limit=1, budget=25)

    result = runner.run(data, runner._Child())

    assert result["status"] == "ok"
    assert result["timed_out"] is timed_out


@pytest.mark.parametrize("stage", ["code", "file"])
def test_agr_03_630_parent_preempted_after_send_still_sets_timed_out(fake: Any, stage: str) -> None:
    """Bola to'liq `limit` ishladi, ota esa yuborgandan keyin 0.25 s kechikdi (CPU raqobati).

    Avval vaqt yuborishdan keyin o'lchanardi: 1.0 - 0.25 < limit — `timed_out` yo'qolardi va AGR-04
    cooldown ishlamasdi (yuklamada `single_test_timeout` va `swallowed_...` testlari yiqilardi).
    """
    code_delay, file_delay = (1.0, 0.25) if stage == "code" else (0.25, 1.0)
    runner, sim = fake([(code_delay, _code_ok), (file_delay, _rows(False, 1000))])
    sim.preempt = 0.25
    data = _data(runner, _tests(("a", "visible", OK)), time_limit=1, budget=25)

    result = runner.run(data, runner._Child())

    assert result["timed_out"] is True


# --- #727: importlar (bola tayyor bo'lishi) vaqt chegarasi va byudjetdan tashqarida --------------


def _ready(import_ms: int) -> Reply:
    return lambda _: {"ready": True, "import_ms": import_ms}


def test_agr_02_727_import_time_is_outside_limit_and_budget(fake: Any) -> None:
    runner, sim = fake([(6.0, _ready(6000)), (0.5, _code_ok), (0.25, _rows(True, 250))])
    child = runner._Child()

    child.wait_ready()
    result = runner.run(_data(runner, _tests(("a", "visible", OK)), time_limit=1, budget=1), child)

    assert sim.now - START == 6.75
    assert (result["status"], result["timed_out"]) == ("ok", False)
    assert (child.import_ms, child.code_ms, child.tests_ms) == (6000, 500, 250)


def test_agr_02_727_child_that_never_gets_ready_is_broken(fake: Any) -> None:
    runner, sim = fake([(None, _ready(0))])
    with pytest.raises(runner._Broken):
        runner._Child().wait_ready()
    assert sim.now - START == runner.READY_LIMIT
    assert sim.received == [{"go": True}]  # talaba kodi yuborilmadi


def test_agr_02_727_child_killed_while_idle_is_broken(fake: Any) -> None:
    """Tayyor bo'lgach o'lgan bola (OOM-killer): `ready` qatori pipe'da tursa ham aniqlanadi."""
    runner, sim = fake([(0.0, _ready(900))])
    sim.exit_code = -9
    with pytest.raises(runner._Broken):
        runner._Child().wait_ready()


def test_agr_02_727_ready_and_budget_fit_into_launcher_wall_timeout() -> None:
    launcher = _load("mlab_sandbox_launcher_727", RUNNER.with_name("launcher.py"))
    runner = _load_runner()
    assert runner.READY_LIMIT + GRADING_BUDGET < launcher.WALL_TIMEOUT


# --- haqiqiy runner (subprocess): faqat natija mazmuni -------------------------------------------


def test_agr_03_547_real_runner_budget_error_and_kept_results() -> None:
    # Haqiqiy alarm bilan: 8 x 1 s osilgan fayl 5 s byudjetdan oshadi (yuklamada ham oshadi).
    payload = {
        "code": "x = 1",
        "params": {},
        "time_limit": 1,
        "budget": 5,
        "tests": _tests(
            ("a", "visible", OK),
            *[(f"h{i}", "visible", HANG) for i in range(8)],
            ("z", "hidden", OK),
        ),
    }
    result = _run(payload)
    assert result["status"] == "code_error"
    assert result["error"] == "Vaqt tugadi (umumiy 5 s)"
    assert result["timed_out"] is True
    first, *rest = result["tests"]
    assert first["passed"] is True
    assert len(rest) == 9
    assert not any(row["passed"] for row in rest)


def test_agr_03_547_real_runner_swallowed_timeout_hits_budget() -> None:
    payload = {
        "code": "x = 1\n" + SPIN,
        "params": {},
        "time_limit": 2,
        "budget": 3,
        "tests": _tests(("s", "visible", SWALLOW)),
    }
    result = _run(payload)
    assert result["status"] == "code_error"
    assert result["error"] == "Vaqt tugadi (umumiy 3 s)"
    assert result["timed_out"] is True


def test_agr_03_547_student_code_timeout_is_timed_out() -> None:
    payload = {
        "code": "while True:\n    pass\n",
        "params": {},
        "time_limit": 1,
        "tests": _tests(("a", "visible", OK)),
    }
    result = _run(payload)
    assert result["error"] == "Vaqt tugadi (1 s)"
    assert result["timed_out"] is True


def test_agr_03_547_single_test_timeout_is_timed_out_but_status_ok() -> None:
    payload = {
        "code": "x = 1",
        "params": {},
        "time_limit": 1,
        "tests": _tests(("a", "visible", OK), ("b", "visible", HANG)),
    }
    result = _run(payload)
    assert result["status"] == "ok"
    assert result["timed_out"] is True
    assert [row["passed"] for row in result["tests"]] == [True, False]


def test_agr_03_547_swallowed_test_timeout_reported_as_pass_still_timed_out() -> None:
    # Talaba obyekti `_Timeout` ni yutib, limitdan keyin oddiy qaytadi — test "o'tdi" ko'rinadi,
    # lekin ota vaqtni o'zi o'lchaydi (security-reviewer, #547).
    code = "x = 1\nimport time\ndef slow():\n    end = time.monotonic() + 2\n"
    code += "    while time.monotonic() < end:\n        try:\n            pass\n"
    code += "        except BaseException:\n            pass\n"
    payload = {
        "code": code,
        "params": {},
        "time_limit": 1,
        "tests": _tests(("a", "visible", "def test_s(ns, params):\n    ns['slow']()\n")),
    }
    result = _run(payload)
    assert result["status"] == "ok"
    assert result["timed_out"] is True


def test_agr_03_547_forged_timeout_message_does_not_set_flag() -> None:
    forged = "def test_f(ns, params):\n    raise AssertionError('Vaqt tugadi (1 s)')\n"
    payload = {
        "code": "x = 1",
        "params": {},
        "time_limit": 1,
        "tests": _tests(("a", "visible", forged)),
    }
    result = _run(payload)
    assert result["timed_out"] is False


def test_agr_03_547_fast_run_not_timed_out_and_default_budget() -> None:
    payload = {"code": "x = 1", "params": {}, "tests": _tests(("a", "visible", OK))}
    result = _run(payload)
    assert result["status"] == "ok"
    assert result["timed_out"] is False


def test_agr_03_547_budget_validated() -> None:
    for budget in (0, 56, "25", 2.5, True):
        result = _run({"code": "x = 1", "params": {}, "budget": budget, "tests": []})
        assert result == {"status": "bad_input", "error": "budget"}
