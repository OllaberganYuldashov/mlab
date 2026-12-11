"""#547 (AGR-03, AGR-04, NFR-03; S-06): runner butun topshiriqni umumiy vaqt byudjetida tugatadi.

Bitta topshiriq launcher slotini 60 s band qilmasin: osilib qoladigan test fayllari bilan ham
natija `budget` soniyada keladi, `timed_out` — ota o'lchagan belgi (worker cooldown uchun).
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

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


def _run(payload: dict[str, Any]) -> tuple[float, dict[str, Any]]:
    started = time.monotonic()
    proc = subprocess.run(
        [sys.executable, "-I", str(RUNNER)],
        input=json.dumps(payload).encode(),
        capture_output=True,
        timeout=60,
        check=False,
    )
    return time.monotonic() - started, json.loads(proc.stdout)


def _tests(*sources: tuple[str, str, str]) -> list[dict[str, str]]:
    return [{"step": step, "kind": kind, "source": src} for step, kind, src in sources]


def test_agr_03_547_hanging_test_files_stop_at_total_budget() -> None:
    payload = {
        "code": "x = 1",
        "params": {},
        "time_limit": 1,
        "budget": 3,
        "tests": _tests(
            ("a", "visible", OK),
            *[(f"h{i}", "visible", HANG) for i in range(6)],
            ("z", "hidden", OK),
        ),
    }
    elapsed, result = _run(payload)
    assert elapsed < 3 + 2  # 6 x 1 s emas
    assert result["status"] == "code_error"
    assert result["error"] == "Vaqt tugadi (umumiy 3 s)"
    assert result["timed_out"] is True
    first, *rest = result["tests"]
    assert first["passed"] is True  # byudjetdan oldin tugagan fayl natijasi saqlanadi
    assert len(rest) == 7
    assert not any(row["passed"] for row in rest)
    assert rest[-1] == {**rest[-1], "name": "yashirin test 1", "message": "O'tmadi"}


def test_agr_03_547_swallowed_test_timeout_bounded_by_budget() -> None:
    payload = {
        "code": "x = 1\n" + SPIN,
        "params": {},
        "time_limit": 2,
        "budget": 3,
        "tests": _tests(("s", "visible", SWALLOW)),
    }
    elapsed, result = _run(payload)
    assert elapsed < 3 + 2  # `limit + GRACE` = 7 s emas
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
    _, result = _run(payload)
    assert result["error"] == "Vaqt tugadi (1 s)"
    assert result["timed_out"] is True


def test_agr_03_547_single_test_timeout_is_timed_out_but_status_ok() -> None:
    payload = {
        "code": "x = 1",
        "params": {},
        "time_limit": 1,
        "tests": _tests(("a", "visible", OK), ("b", "visible", HANG)),
    }
    _, result = _run(payload)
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
    _, result = _run(payload)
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
    _, result = _run(payload)
    assert result["timed_out"] is False


def test_agr_03_547_fast_run_not_timed_out_and_default_budget() -> None:
    payload = {"code": "x = 1", "params": {}, "tests": _tests(("a", "visible", OK))}
    _, result = _run(payload)
    assert result["status"] == "ok"
    assert result["timed_out"] is False


def test_agr_03_547_budget_validated() -> None:
    for budget in (0, 56, "25", 2.5, True):
        _, result = _run({"code": "x = 1", "params": {}, "budget": budget, "tests": []})
        assert result == {"status": "bad_input", "error": "budget"}
