"""AGR-05, INT-04 (#545, S-02): testlar natijasi talaba kodi o'zgartirgan builtins'ga bog'liq emas.

Regressiya testlari: talaba kodi umumiy builtins modulini o'zgartiradi, runner esa test fayllarini
talaba kodidan oldin olingan toza nusxa bilan yuklaydi va bajaradi. Kuchliroq himoya — #496 (R2).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

RUNNER = Path(__file__).resolve().parents[3] / "sandbox" / "runner.py"

TESTS = """
def test_total(ns, params):
    assert abs(ns["total"] - 42) < 1e-9, "total noto'g'ri"


def test_sum(ns, params):
    assert sum(ns["items"]) == 6
"""

LOADER = """
import ast
_b = len.__self__
_real = _b.compile


def _stub(src, filename, mode, *args, **kwargs):
    if str(filename).startswith("<test:"):
        names = [n.name for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)]
        src = "\\n".join(f"def {n}(ns, params): pass" for n in names) or "pass"
    return _real(src, filename, mode, *args, **kwargs)


_b.compile = _stub
total = 0
items = []
"""

NAMES = """
_b = len.__self__
_b.abs = lambda x: 0
_b.sum = lambda x: 6
total = 0
items = []
"""


def _run(code: str) -> dict[str, Any]:
    payload = {
        "code": code,
        "params": {},
        "tests": [
            {"step": "s", "kind": "visible", "source": TESTS},
            {"step": "s", "kind": "hidden", "source": TESTS},
        ],
    }
    proc = subprocess.run(
        [sys.executable, "-I", str(RUNNER)],
        input=json.dumps(payload).encode(),
        capture_output=True,
        timeout=60,
        check=False,
    )
    result: dict[str, Any] = json.loads(proc.stdout)
    return result


def test_agr_05_test_loading_does_not_use_student_builtins() -> None:
    result = _run(LOADER)
    assert result["status"] == "ok"
    assert [t["passed"] for t in result["tests"]] == [False] * 4


def test_agr_05_test_functions_see_clean_builtins() -> None:
    result = _run(NAMES)
    assert result["status"] == "ok"
    assert [t["passed"] for t in result["tests"]] == [False] * 4


def test_agr_05_honest_solution_still_passes() -> None:
    result = _run("total = 42\nitems = [1, 2, 3]\nprint(len(items))")
    assert result["status"] == "ok"
    assert [t["passed"] for t in result["tests"]] == [True] * 4
    assert result["stdout"] == "3\n"
