"""AGR-02, AGR-03 (#727): iliq konteyner haqiqiy Docker bilan.

Cheklovlar, bir martalik ishlatish va launcher o'lganda tozalash.

Ishga tushirish — `test_image_attacks.py` dagi kabi (image kerak).
"""

from __future__ import annotations

import importlib.util
import json
import os
import signal
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

IMAGE = os.environ.get("SANDBOX_IMAGE", "mlab-sandbox:dev")
LAUNCHER = Path(__file__).resolve().parents[1] / "launcher.py"

_spec = importlib.util.spec_from_file_location("mlab_launcher_real", LAUNCHER)
assert _spec is not None
assert _spec.loader is not None
launcher_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(launcher_mod)


def _docker(*args: str) -> str:
    return subprocess.run(
        ["docker", *args], capture_output=True, text=True, timeout=30, check=False
    ).stdout


def _wait(condition: Callable[[], bool]) -> None:
    deadline = time.monotonic() + 30
    while not condition():
        assert time.monotonic() < deadline, "kutilgan holat kelmadi"
        time.sleep(0.1)


def _running(name: str) -> bool:
    return name in _docker("ps", "--filter", f"name={name}", "--format", "{{.Names}}")


@pytest.fixture
def launcher() -> Iterator[Any]:
    instance = launcher_mod.Launcher(IMAGE, warm=1)
    instance.refill()
    _wait(lambda: _running(instance._pool[0].name))
    yield instance
    for container in instance._pool:
        _docker("rm", "-f", container.name)


def _run(launcher: Any, code: str) -> dict[str, Any]:
    check = "def test_ok(ns, params):\n    assert ns.get('ok') is True, repr(ns.get('ok'))\n"
    payload = {
        "code": code,
        "params": {},
        "time_limit": 20,
        "tests": [{"step": "s", "kind": "visible", "source": check}],
    }
    result: dict[str, Any] = launcher.run(json.dumps(payload).encode())
    return result


def test_agr_03_727_warm_container_has_all_limits(launcher: Any) -> None:
    info = json.loads(_docker("inspect", launcher._pool[0].name))[0]
    host = info["HostConfig"]
    assert host["NetworkMode"] == "none"
    assert host["ReadonlyRootfs"] is True
    assert host["Tmpfs"] == {"/tmp": "size=64m,noexec"}
    assert (host["Memory"], host["MemorySwap"]) == (512 * 2**20, 512 * 2**20)
    assert host["NanoCpus"] == 10**9
    assert host["PidsLimit"] == 64
    assert host["CapDrop"] == ["ALL"]
    assert host["SecurityOpt"] == ["no-new-privileges"]
    assert host["Privileged"] is False
    assert not host["Binds"]
    assert info["Config"]["User"] == "10003:10003"


def test_agr_03_727_nothing_survives_between_attempts(launcher: Any) -> None:
    """Birinchi talaba fayl va modulni o'zgartiradi — ikkinchisi toza konteynerda ishlaydi."""
    first = launcher._pool[0].name
    dirty = "import os, numpy\nopen('/tmp/iz', 'w').write('x')\nnumpy.iz = 1\nok = True\n"
    assert _run(launcher, dirty)["tests"][0]["passed"] is True
    assert not _running(first)

    second = launcher._pool[0].name
    assert second != first
    clean = "import os, numpy\nok = not os.path.exists('/tmp/iz') and not hasattr(numpy, 'iz')\n"
    result = _run(launcher, clean)
    assert result["tests"][0]["passed"] is True, result
    assert "timings" not in result


def test_agr_02_727_preload_list_matches_image() -> None:
    """Runner yo'q modulni jim o'tkazib yuboradi — ro'yxat shu yerda image bilan solishtiriladi."""
    script = (
        "import importlib, sys; sys.path.insert(0, '/opt/mlab')\n"
        "import runner\n"
        "for name in runner.PRELOAD: importlib.import_module(name)\n"
        "print(len(sys._current_frames()), len(runner.PRELOAD))\n"
    )
    proc = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "-i",
            *launcher_mod.LIMITS,
            "--entrypoint",
            "python",
            IMAGE,
            "-I",
            "-",
        ],
        input=script,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    threads, count = map(int, proc.stdout.split())
    assert threads == 1  # aks holda har urinish "fonda thread qoldirdi" deb rad etilardi
    assert count > 0


def test_agr_03_727_warm_container_dies_with_launcher() -> None:
    """Launcher majburan o'ldirilsa (SIGKILL) ham iliq konteyner serverda qolib ketmaydi."""
    script = (
        "import importlib.util, sys, time\n"
        f"spec = importlib.util.spec_from_file_location('l', {str(LAUNCHER)!r})\n"
        "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
        f"launcher = m.Launcher({IMAGE!r}, warm=1); launcher.refill()\n"
        "print(launcher._pool[0].name, flush=True); time.sleep(300)\n"
    )
    proc = subprocess.Popen([sys.executable, "-c", script], stdout=subprocess.PIPE, text=True)
    assert proc.stdout is not None
    name = proc.stdout.readline().strip()
    try:
        _wait(lambda: _running(name))
    finally:
        proc.send_signal(signal.SIGKILL)
        proc.wait()
        proc.stdout.close()
    _wait(lambda: not _running(name))
