"""#557 (ARX-10, S-11): build vaqtida olinadigan binarlar git'da emas (ADR-0006, ADR-0008).

`frontend/scripts/fetch-pyodide.mjs` Pyodide'ni (SHA-256 bilan) va stlite'ni (npm integrity bilan)
`frontend/public/` ga build paytida qo'yadi; ular `.gitignore` da. Kuzatiladigan fayl qayta
qo'shilsa — repo yana ~80 MB ga o'sadi va xesh tekshiruvi aylanib o'tiladi.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
GENERATED = ("frontend/public/pyodide", "frontend/public/stlite")


@pytest.mark.skipif(not (ROOT / ".git").exists(), reason="git checkout emas (image ichida)")
def test_arx_10_557_generated_binaries_not_tracked() -> None:
    git = shutil.which("git")
    assert git is not None
    tracked = subprocess.run(
        [git, "-C", str(ROOT), "ls-files", "--", *GENERATED],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert tracked == []


def test_arx_10_557_generated_dirs_are_ignored() -> None:
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    for path in GENERATED:
        assert f"{path}/" in ignored
