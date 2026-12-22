"""Grading testlari uchun umumiy fixture'lar (AGR-07, NFR-08)."""

from __future__ import annotations

from pathlib import Path

import pytest

_IND_ASSIGNMENT = """code: A01
title: Mustaqil sinov
topic: M01
statement: |
  Asosiy shart: `{n}`.
steps:
  - key: calc
    title: Hisoblash
    points: 100
"""

_IND_TASK_YAML = """statement: |
  Mustaqil shart: `{n}` uchun `ind` ni hisoblang.
steps:
  - key: prep
    title: Tayyorlash
    points: 40
  - key: model
    title: Model
    points: 60
"""


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def ind_content(tmp_path: Path) -> Path:
    """Asosiy va mustaqil topshiriq (AGR-07) qismlari bor minimal kontent."""
    root = tmp_path / "content"
    lab = "labs/A01-sinov"
    _write(root, f"{lab}/assignment.yaml", _IND_ASSIGNMENT)
    for level in ("basic", "medium", "advanced"):
        for n in range(1, 6):
            _write(root, f"{lab}/variants/{level}-{n}.yaml", f"params:\n  n: {n}\n")
    _write(root, f"{lab}/tests/visible/calc.py", "def test_v(ns, params):\n    assert 'x' in ns\n")
    _write(
        root,
        f"{lab}/tests/hidden/calc.py",
        "def test_h(ns, params):\n    assert ns['x'] == params['n']\n",
    )
    _write(root, f"{lab}/solutions/solution.py", "x = {n}\n")

    # Mustaqil topshiriq qismi
    _write(root, f"{lab}/independent/task.yaml", _IND_TASK_YAML)
    _write(
        root,
        f"{lab}/independent/tests/visible/prep.py",
        "def test_ind_prep_v(ns, params):\n    assert 'a' in ns\n",
    )
    _write(
        root,
        f"{lab}/independent/tests/hidden/prep.py",
        "def test_ind_prep_h(ns, params):\n    assert ns['a'] == params['n']\n",
    )
    _write(
        root,
        f"{lab}/independent/tests/hidden/model.py",
        "def test_ind_model_h(ns, params):\n    assert ns['ind'] == params['n'] * 10\n",
    )
    _write(root, f"{lab}/independent/solutions/solution.py", "a = {n}\nind = {n} * 10\n")
    (root / "datasets").mkdir(exist_ok=True)
    return root
