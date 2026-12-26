"""AGR-02, AGR-03 (#727): iliq konteyner havzasi va vaqt o'lchovlari — soxta `docker` CLI bilan.

Haqiqiy Docker bilan (cheklovlar, bir martalik konteyner, launcher o'lganda tozalash) —
`sandbox/tests/test_warm_container.py`.
"""

from __future__ import annotations

import importlib.util
import json
import os
import signal
import subprocess
import sys
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

SANDBOX = Path(__file__).resolve().parents[3] / "sandbox"
RUNNER = SANDBOX / "runner.py"


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


launcher_mod = _load("mlab_sandbox_launcher_warm", SANDBOX / "launcher.py")

# `run`: konteyner boshlanishi va tugashi alohida qatorda — bir vaqtdagi sonini sanash uchun.
# `mode` payload o'qilgandan KEYIN olinadi; `exit-now` — stdin'ni kutmasdan tugaydi (Docker o'lgan).
FAKE_DOCKER = """#!{python}
import json, os, sys, time
def log(**row):
    fd = os.open(os.environ["FAKE_LOG"], os.O_WRONLY | os.O_APPEND | os.O_CREAT)
    os.write(fd, (json.dumps(row) + "\\n").encode())
    os.close(fd)
def mode():
    return open(os.environ["FAKE_MODE"]).read().strip()
started = time.monotonic()
args = sys.argv[1:]
if args[0] == "rm":
    log(event="rm", name=args[-1])
    if mode() == "slow-rm":
        time.sleep(30)
    if mode() == "rm-gone":
        sys.exit("Error response from daemon: No such container: " + args[-1])
    if mode() == "rm-fails":
        sys.exit("Cannot connect to the Docker daemon")
    sys.exit(0)
if args[0] != "run":
    sys.exit(0)
name = args[args.index("--name") + 1]
log(event="start", name=name, args=args)
if mode() == "exit-now":
    log(event="end", name=name)
    sys.exit(125)
data = sys.stdin.buffer.read()
if not data:
    log(event="end", name=name)
    sys.exit(2)
log(event="payload", name=name, data=data.decode())
result = {{"status": "ok", "tests": [], "by": name}}
if mode() == "timings":
    result["timings"] = {{"started": started, "import_ms": 900, "ready_wait_ms": 0,
                          "code_ms": 40, "tests_ms": 7}}
elif mode() == "bad-timings":
    result["timings"] = {{"started": "x", "import_ms": -1, "ready_wait_ms": True,
                          "code_ms": "maxfiy", "tests_ms": 10**9}}
elif mode() == "busy":
    time.sleep(0.2)
elif mode() == "not-ready":
    log(event="end", name=name)
    sys.exit(3)
sys.stdout.write(json.dumps(result))
sys.stdout.flush()
log(event="end", name=name)
"""


class Fake:
    def __init__(self, tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.bin = tmp / "docker"
        self.bin.write_text(FAKE_DOCKER.format(python=sys.executable))
        self.bin.chmod(0o755)
        self.log = tmp / "calls.jsonl"
        self.mode_file = tmp / "mode"
        self.mode("ok")
        monkeypatch.setenv("FAKE_LOG", str(self.log))
        monkeypatch.setenv("FAKE_MODE", str(self.mode_file))

    def mode(self, value: str) -> None:
        self.mode_file.write_text(value)

    def rows(self, event: str | None = None) -> list[dict[str, Any]]:
        if not self.log.exists():
            return []
        rows = [json.loads(line) for line in self.log.read_text().splitlines()]
        return [r for r in rows if event is None or r["event"] == event]


@pytest.fixture
def fake(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Fake:
    return Fake(tmp_path, monkeypatch)


@pytest.fixture
def make(fake: Fake) -> Any:
    made: list[Any] = []

    def build(warm: int = 1) -> Any:
        launcher = launcher_mod.Launcher(
            "mlab-sandbox:test", docker=str(fake.bin), wall_timeout=10, warm=warm
        )
        made.append(launcher)
        return launcher

    yield build
    for launcher in made:  # kutayotgan soxta jarayonlar stdin EOF bilan tugaydi
        for container in launcher._pool:
            container.proc.stdin.close()
            container.wait(5)


def _wait(condition: Callable[[], bool]) -> None:
    deadline = time.monotonic() + 15
    while not condition():
        assert time.monotonic() < deadline, "kutilgan holat kelmadi"
        time.sleep(0.02)


def _payload(tag: str = "x = 1") -> bytes:
    return json.dumps({"code": tag, "params": {}, "tests": []}).encode()


def _events(caplog: pytest.LogCaptureFixture, event: str) -> list[dict[str, Any]]:
    rows = [json.loads(r.getMessage()) for r in caplog.records if r.name == "sandbox.launcher"]
    return [r for r in rows if r["event"] == event]


def test_agr_02_727_request_uses_container_started_beforehand(make: Any, fake: Fake) -> None:
    launcher = make()
    launcher.refill()
    _wait(lambda: len(fake.rows("start")) == 1)
    warm = fake.rows("start")[0]
    assert fake.rows("payload") == []  # iliq konteyner hali hech narsa olmagan

    result = launcher.run(_payload())

    assert result["by"] == warm["name"]
    # Cheklovlar iliq konteynerda ham o'sha — so'rovdan oldin ham, keyin ham.
    args = warm["args"]
    assert tuple(args[args.index("mlab.sandbox=1") + 1 : -1]) == launcher_mod.LIMITS


def test_agr_03_727_every_attempt_gets_its_own_container(make: Any, fake: Fake) -> None:
    launcher = make()
    launcher.refill()

    names = [launcher.run(_payload(f"x = {i}"))["by"] for i in range(3)]

    assert len(set(names)) == 3
    payloads = fake.rows("payload")
    assert [p["name"] for p in payloads] == names  # har konteynerga bitta payload
    assert [json.loads(p["data"])["code"] for p in payloads] == ["x = 0", "x = 1", "x = 2"]
    assert [r["name"] for r in fake.rows("rm")] == names  # ishlatilgani darhol o'chiriladi
    _wait(lambda: len(fake.rows("start")) == 4)  # keyingi urinish uchun yangisi isitildi
    assert fake.rows("start")[-1]["name"] not in names


@pytest.mark.parametrize("warm", [1, 2])
def test_nfr_18_727_running_plus_warm_never_exceeds_two(make: Any, fake: Fake, warm: int) -> None:
    """RAM byudjeti: 2 x 512 MB. Launcher'dagi kabi joy (`slots`) bilan parallel so'rovlar."""
    fake.mode("busy")
    launcher = make(warm)
    launcher.refill()

    def submit(i: int) -> str:
        with launcher.slots:
            return str(launcher.run_reserved(_payload(f"x = {i}"))["by"])

    with ThreadPoolExecutor(max_workers=4) as pool:
        names = list(pool.map(submit, range(8)))

    assert len(set(names)) == 8
    live: set[str] = set()
    peak = 0
    for row in fake.rows():
        if row["event"] == "start":
            live.add(row["name"])
        elif row["event"] == "end":
            live.discard(row["name"])
        peak = max(peak, len(live))
    assert peak == launcher_mod.MAX_PARALLEL


def test_agr_04_727_dead_warm_container_is_replaced(
    make: Any, fake: Fake, caplog: pytest.LogCaptureFixture
) -> None:
    """Docker qayta ishga tushsa iliq konteyner o'ladi: talaba 0 ball emas, natijasini oladi."""
    fake.mode("exit-now")
    launcher = make()
    launcher.refill()
    _wait(lambda: not launcher._pool[0].alive())
    fake.mode("ok")

    with caplog.at_level("INFO", logger="sandbox.launcher"):
        result = launcher.run(_payload())

    assert result["status"] == "ok"
    assert _events(caplog, "launcher.warm_dead") == [
        {"event": "launcher.warm_dead", "returncode": 125}
    ]
    assert _events(caplog, "launcher.timings")[0]["warm"] is False
    dead = fake.rows("start")[0]["name"]
    _wait(lambda: dead in [r["name"] for r in fake.rows("rm")])


def test_agr_04_727_runner_not_ready_is_retried_not_graded(make: Any, fake: Fake) -> None:
    fake.mode("not-ready")
    with pytest.raises(launcher_mod.DockerUnavailable):
        make().run(_payload())


def test_agr_02_727_warm_start_failure_does_not_stop_launcher(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    launcher = launcher_mod.Launcher("mlab-sandbox:test", docker=str(tmp_path / "yoq"), warm=2)
    with caplog.at_level("WARNING", logger="sandbox.launcher"):
        launcher.refill()
    assert _events(caplog, "launcher.warm_failed") == [
        {"event": "launcher.warm_failed", "reason": "FileNotFoundError"}
    ]
    with pytest.raises(launcher_mod.DockerUnavailable):
        launcher.run(_payload())
    assert launcher._running == 0  # joy hisobi qaytarildi


@pytest.mark.parametrize("mode", ["slow-rm", "rm-fails"])
def test_nfr_18_727_not_removed_container_stays_in_ram_budget(
    make: Any, fake: Fake, mode: str
) -> None:
    """O'chirilmagan konteyner hisobda qoladi: navbatdagi urinish ham yangisini isitmaydi."""
    fake.mode(mode)
    launcher = make(warm=2)
    launcher.remove_timeout = 0.5
    launcher.remove_retry_timeout = 3  # `slow-rm`: fondagi urinish ham shuncha osiladi
    retries: list[str] = []
    launcher._remove_later = retries.append  # fondagi qayta urinish hali tugamagan holat

    launcher.run(_payload())
    launcher.run(_payload())
    launcher.refill()

    _wait(lambda: len(retries) == 2)
    assert (launcher._running, len(launcher._pool)) == (2, 0)

    fake.mode("ok")
    for name in retries:
        launcher_mod.Launcher._remove_later(launcher, name)
    assert (launcher._running, len(launcher._pool)) == (0, 2)


def test_agr_03_727_already_removed_container_is_not_an_error(make: Any, fake: Fake) -> None:
    fake.mode("rm-gone")
    launcher = make()
    launcher.run(_payload())
    assert (launcher._running, len(launcher._pool)) == (0, 1)


def test_agr_02_727_thread_failure_does_not_leak_slot_or_process(
    make: Any, fake: Fake, monkeypatch: pytest.MonkeyPatch
) -> None:
    launcher = make()

    def no_threads(self: Any) -> None:
        raise RuntimeError("can't start new thread")

    with monkeypatch.context() as patch:
        patch.setattr(launcher_mod.threading.Thread, "start", no_threads)
        launcher.refill()
        with pytest.raises(launcher_mod.DockerUnavailable):
            launcher.run(_payload())
    assert (launcher._running, len(launcher._pool)) == (0, 0)
    assert launcher.run(_payload())["status"] == "ok"


def test_agr_02_727_warm_zero_keeps_cold_starts(make: Any, fake: Fake) -> None:
    launcher = make(warm=0)
    launcher.refill()
    assert fake.rows() == []
    launcher.run(_payload())
    assert len(fake.rows("start")) == 1


def test_agr_02_727_timings_are_logged_and_removed_from_result(
    make: Any, fake: Fake, caplog: pytest.LogCaptureFixture
) -> None:
    fake.mode("timings")
    launcher = make()
    launcher.refill()
    with caplog.at_level("INFO", logger="sandbox.launcher"):
        result = launcher.run(_payload("maxfiy_kod = 1"))

    assert set(result) == {"status", "tests", "by"}  # worker shartnomasi o'zgarmadi
    (row,) = _events(caplog, "launcher.timings")
    assert row == {
        "event": "launcher.timings",
        "warm": True,
        "total_ms": row["total_ms"],
        "start_ms": row["start_ms"],
        "import_ms": 900,
        "ready_wait_ms": 0,
        "code_ms": 40,
        "tests_ms": 7,
    }
    assert row["total_ms"] >= 0
    assert row["start_ms"] >= 0
    assert "maxfiy_kod" not in caplog.text


def test_agr_02_727_unreasonable_timings_are_not_logged(
    make: Any, fake: Fake, caplog: pytest.LogCaptureFixture
) -> None:
    fake.mode("bad-timings")
    with caplog.at_level("INFO", logger="sandbox.launcher"):
        make().run(_payload())
    (row,) = _events(caplog, "launcher.timings")
    keys = ("start_ms", "import_ms", "ready_wait_ms", "code_ms", "tests_ms")
    assert [row[k] for k in keys] == [None] * 5


@pytest.mark.parametrize("value", ["-1", "3", "bir", "1.5"])
def test_agr_02_727_bad_warm_setting_fails_fast(
    value: str, monkeypatch: pytest.MonkeyPatch, fake: Fake, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("SANDBOX_IMAGE", "mlab-sandbox:test")
    monkeypatch.setenv("SANDBOX_LAUNCHER_TOKEN", "x" * 40)
    monkeypatch.setenv("SANDBOX_WARM_CONTAINERS", value)
    monkeypatch.setattr(launcher_mod.Launcher, "reap", lambda self: pytest.fail("ishga tushdi"))
    with caplog.at_level("ERROR", logger="sandbox.launcher"):
        assert launcher_mod.main() == 2
    assert "SANDBOX_WARM_CONTAINERS" in caplog.text


def test_agr_02_727_warm_setting_default_and_values() -> None:
    assert launcher_mod.warm_count("") == launcher_mod.DEFAULT_WARM == 1
    assert launcher_mod.warm_count("0") == 0
    assert launcher_mod.warm_count(" 2 ") == 2


# --- runner: bola stdin'dan oldin tayyor turadi ---


def _children(pid: int) -> list[int]:
    out = []
    for entry in os.listdir("/proc"):
        if entry.isdigit():
            try:
                stat = Path(f"/proc/{entry}/stat").read_bytes()
            except OSError:
                continue
            state, ppid = stat.rsplit(b")", 1)[1].split()[:2]
            if int(ppid) == pid and state != b"Z":
                out.append(int(entry))
    return out


def _idle_runner() -> tuple[subprocess.Popen[bytes], int]:
    proc = subprocess.Popen(
        [sys.executable, "-I", str(RUNNER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    )
    _wait(lambda: len(_children(proc.pid)) == 1)
    return proc, _children(proc.pid)[0]


def test_agr_02_727_idle_runner_grades_payload_and_reports_timings() -> None:
    proc, _ = _idle_runner()
    test = {"step": "s", "kind": "hidden", "source": "def test_x(ns, params):\n    assert ns['x']"}
    out, _ = proc.communicate(
        json.dumps({"code": "x = 1", "params": {}, "tests": [test]}).encode(), timeout=30
    )
    result = json.loads(out)
    assert proc.returncode == 0
    assert (result["status"], result["tests"][0]["passed"]) == ("ok", True)
    timings = result["timings"]
    assert 0 < timings.pop("started") <= time.monotonic()
    assert set(timings) == {"import_ms", "ready_wait_ms", "code_ms", "tests_ms"}
    assert all(type(v) is int and v >= 0 for v in timings.values())


def test_agr_04_727_child_killed_while_idle_gives_exit_code_3() -> None:
    """Xost OOM-killer iliq bolani o'ldirsa: natija yo'q, launcher 503 — worker qayta urinadi."""
    proc, child = _idle_runner()
    os.kill(child, signal.SIGKILL)
    _wait(lambda: _children(proc.pid) == [])
    out, _ = proc.communicate(_payload(), timeout=30)
    assert (proc.returncode, out) == (launcher_mod.RUNNER_NOT_READY, b"")


def test_agr_02_727_idle_runner_exits_on_eof_without_leaving_child() -> None:
    """Launcher o'lsa stdin yopiladi — iliq konteyner RAM'da abadiy qolmaydi."""
    proc, child = _idle_runner()
    out, _ = proc.communicate(b"", timeout=30)
    assert (proc.returncode, json.loads(out)["status"]) == (2, "bad_input")
    assert not Path(f"/proc/{child}").exists()


@pytest.fixture
def modules(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    (tmp_path / "mlab_noisy_727.py").write_text(
        "import sys\nprint('a')\nprint('b', file=sys.stderr)"
    )
    (tmp_path / "mlab_broken_727.py").write_text("raise RuntimeError('buzuq')")
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.delitem(sys.modules, "mlab_noisy_727", raising=False)
    runner = _load("mlab_sandbox_runner_727", RUNNER)
    monkeypatch.setattr(runner, "PRELOAD", ("mlab_yoq_727", "mlab_broken_727", "mlab_noisy_727"))
    return runner


def test_agr_02_727_preload_is_silent_and_skips_broken_modules(
    modules: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    r, w = os.pipe()
    try:
        assert modules._preload(r) >= 0
    finally:
        os.close(r)
        os.close(w)
    assert "mlab_noisy_727" in sys.modules
    assert capsys.readouterr() == ("", "")


def test_agr_02_727_preload_stops_when_request_is_waiting(modules: ModuleType) -> None:
    """Uzluksiz yuklamada sovuq konteyner keraksiz importlar bilan navbatni cho'zmaydi."""
    r, w = os.pipe()
    try:
        os.write(w, b'{"go": true}\n')
        modules._preload(r)
    finally:
        os.close(r)
        os.close(w)
    assert "mlab_noisy_727" not in sys.modules


def test_agr_02_727_preloaded_names_are_not_given_to_student() -> None:
    """Modul oldindan yuklangan bo'lsa ham talaba uni o'zi import qilishi shart (brauzerdagidek)."""
    runner = _load("mlab_sandbox_runner_727b", RUNNER)
    proc = subprocess.run(
        [sys.executable, "-I", str(RUNNER)],
        input=_payload(
            "print(sorted(k for k in globals() if not k.startswith('__')))\nnp.zeros(1)"
        ),
        capture_output=True,
        timeout=60,
        check=False,
    )
    result = json.loads(proc.stdout)
    assert "numpy" in runner.PRELOAD
    assert result["error"].startswith("NameError: name 'np' is not defined")
    assert result["stdout"] == "[]\n"
