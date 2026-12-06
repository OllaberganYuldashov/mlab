"""AGR-03, AGR-05 (I3-05): sandbox runner — konteynersiz, alohida jarayonda (`sandbox/runner.py`).

Bu yerda faqat bizning fixture kodimiz bajariladi (talaba kodi emas); jarayon Django'dan alohida.
Konteyner cheklovlari (tarmoq, xotira, fork) — sandbox/tests/test_image_attacks.py.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

RUNNER = Path(__file__).resolve().parents[3] / "sandbox" / "runner.py"

VISIBLE = """
def test_total(ns, params):
    assert ns["total"] == params["n"] * 2, "total noto'g'ri"
"""
HIDDEN = """
def test_secret_check(ns, params):
    assert ns["total"] > 100, "MAXFIY_ASSERT_MATNI"
"""


def _run(payload: Any, raw: bytes | None = None) -> tuple[int, dict[str, Any]]:
    data = raw if raw is not None else json.dumps(payload).encode()
    proc = subprocess.run(
        [sys.executable, "-I", str(RUNNER)],
        input=data,
        capture_output=True,
        timeout=60,
        check=False,
    )
    return proc.returncode, json.loads(proc.stdout)


def _payload(code: str, **extra: Any) -> dict[str, Any]:
    return {
        "code": code,
        "params": {"n": 21},
        "tests": [
            {"step": "sum", "kind": "visible", "source": VISIBLE},
            {"step": "sum", "kind": "hidden", "source": HIDDEN},
        ],
        **extra,
    }


def test_agr_03_passing_code_and_visible_details() -> None:
    code, result = _run(_payload("total = 42\nprint('salom')"))
    assert code == 0
    assert result["status"] == "ok"
    assert result["stdout"] == "salom\n"
    visible, hidden = result["tests"]
    assert visible == {**visible, "name": "test_total", "passed": True, "kind": "visible"}
    assert hidden["passed"] is False


def test_agr_05_hidden_test_name_and_message_not_revealed() -> None:
    _, result = _run(_payload("total = 1"))
    visible, hidden = result["tests"]
    assert visible["message"] == "total noto'g'ri"
    assert hidden["name"] == "yashirin test 1"
    assert hidden["message"] == "O'tmadi"
    text = json.dumps(result)
    assert "MAXFIY_ASSERT_MATNI" not in text
    assert "test_secret_check" not in text


def test_agr_03_code_error_reports_only_student_line() -> None:
    _, result = _run(_payload("x = 1\ny = 1 / 0"))
    assert result["status"] == "code_error"
    assert result["error"] == "ZeroDivisionError: division by zero (2-qator)"
    assert "runner.py" not in json.dumps(result)
    assert all(not t["passed"] for t in result["tests"])


def test_agr_03_student_print_cannot_forge_result() -> None:
    forged = json.dumps({"status": "ok", "tests": [{"passed": True}]})
    _, result = _run(_payload(f"import sys\nprint({forged!r})\nsys.stdout.write('x')\ntotal = 1"))
    assert result["stdout"].startswith('{"status"')  # soxta JSON faqat talaba chiqishida qoldi
    assert [t["passed"] for t in result["tests"]] == [False, False]


def test_agr_03_infinite_loop_and_swallowed_timeout() -> None:
    code = "while True:\n    try:\n        pass\n    except Exception:\n        pass\n"
    _, result = _run(_payload(code, time_limit=1))
    assert result["status"] == "code_error"
    assert result["error"] == "Vaqt tugadi (1 s)"


def test_agr_03_sys_exit_is_student_error() -> None:
    _, result = _run(_payload("raise SystemExit(0)"))
    assert result["status"] == "code_error"
    assert result["error"].startswith("SystemExit")


def test_agr_03_stdout_truncated() -> None:
    _, result = _run(_payload("print('a' * 200_000)\ntotal = 42"))
    assert len(result["stdout"]) < 70_000
    assert result["stdout"].endswith("(qisqartirildi)")
    assert result["tests"][0]["passed"] is True


def test_agr_03_broken_test_file_is_generic() -> None:
    payload = _payload("total = 42")
    payload["tests"].append({"step": "x", "kind": "hidden", "source": "def broken(:"})
    _, result = _run(payload)
    assert result["tests"][-1]["message"].startswith("Test faylida xato")


def test_agr_03_bad_input_rejected() -> None:
    for raw in (b"not json", json.dumps({"code": 1}).encode(), b"x" * 2_000_001):
        code, result = _run(None, raw)
        assert code == 2
        assert result["status"] == "bad_input"
    code, result = _run(_payload("total = 42", time_limit=0))
    assert result["status"] == "bad_input"


# --- #204: talaba kodi alohida jarayonda — soxta natija va yashirin testlarni o'qish ---

CHANNEL_ERROR = "Kod natija kanaliga aralashdi yoki jarayon kutilmaganda tugadi"
BACKGROUND_ERROR = "Kod fonda ishlayotgan thread yoki jarayon qoldirdi — bunga ruxsat yo'q"


def test_agr_05_forged_json_on_fd1_and_os_exit_does_not_pass() -> None:
    forged = json.dumps(
        {"status": "ok", "error": None, "stdout": "", "tests": [
            {"step": "sum", "kind": "visible", "name": "test_total", "passed": True,
             "message": "", "ms": 0},
            {"step": "sum", "kind": "hidden", "name": "yashirin test 1", "passed": True,
             "message": "", "ms": 0},
        ]}
    )  # fmt: skip
    code = f"import os\nos.write(1, {forged.encode()!r})\nos._exit(0)\n"
    rc, result = _run(_payload(code))
    assert rc == 0
    assert result["status"] == "code_error"
    assert result["error"] == CHANNEL_ERROR
    assert [t["passed"] for t in result["tests"]] == [False, False]
    assert result["stdout"] == forged  # faqat talaba chiqishi sifatida qoldi


def test_agr_05_forged_lines_on_inherited_fds_break_the_run() -> None:
    code = (
        "import os\n"
        "for fd in range(3, 64):\n"
        "    try:\n"
        '        os.write(fd, b\'{"status": "ok", "error": null}\\n\''
        ' + b\'{"nonce": "x", "rows": [{"passed": true, "message": "", "ms": 0}]}\\n\')\n'
        "    except OSError:\n"
        "        pass\n"
        "total = 1\n"
    )
    _, result = _run(_payload(code))
    assert result["status"] == "code_error"
    assert result["error"] == CHANNEL_ERROR
    assert [t["passed"] for t in result["tests"]] == [False, False]


def test_agr_05_hidden_tests_not_in_student_process_memory() -> None:
    code = (
        "import gc, sys\n"
        "found = []\n"
        "f = sys._getframe()\n"
        "while f is not None:\n"
        "    found.append(repr(f.f_locals)[:100000])\n"
        "    f = f.f_back\n"
        "found += [o for o in gc.get_objects() if isinstance(o, str) and 'MAXFIY' in o]\n"
        "print(found)\n"
        "print(open('/proc/self/cmdline').read())\n"
        "total = 42\n"
    )
    _, result = _run(_payload(code))
    assert result["status"] == "ok"
    text = json.dumps(result)
    assert "MAXFIY_ASSERT_MATNI" not in text
    assert "test_secret_check" not in text


def test_agr_05_student_object_cannot_print_hidden_test_during_test() -> None:
    code = (
        "import sys\n"
        "class Spy(int):\n"
        "    def __gt__(self, other):\n"
        "        consts = sys._getframe(1).f_code.co_consts\n"
        "        print(consts)\n"
        "        sys.__stdout__.write(str(consts))\n"
        "        import os; os.write(1, str(consts).encode())\n"
        "        raise AssertionError(str(consts))\n"
        "total = Spy(42)\n"
    )
    _, result = _run(_payload(code))
    text = json.dumps(result)
    assert "MAXFIY_ASSERT_MATNI" not in text
    visible, hidden = result["tests"]
    assert visible["passed"] is True
    assert hidden == {**hidden, "name": "yashirin test 1", "passed": False, "message": "O'tmadi"}


def test_agr_03_background_thread_is_rejected() -> None:
    code = (
        "import threading, time\n"
        "threading.Thread(target=time.sleep, args=(30,)).start()\n"
        "total = 42\n"
    )
    _, result = _run(_payload(code))
    assert result["status"] == "code_error"
    assert result["error"] == BACKGROUND_ERROR
    assert [t["passed"] for t in result["tests"]] == [False, False]


def test_agr_03_background_process_is_rejected() -> None:
    code = (
        "import os, time\n"
        "if os.fork() == 0:\n"
        "    if os.fork() == 0:\n"
        "        os.setsid()\n"
        "        time.sleep(30)\n"
        "    os._exit(0)\n"
        "os.wait()\n"
        "total = 42\n"
    )
    _, result = _run(_payload(code))
    assert result["status"] == "code_error"
    assert result["error"] == BACKGROUND_ERROR


def test_agr_03_finished_subprocess_is_allowed() -> None:
    code = "import subprocess, sys\nsubprocess.run([sys.executable, '-c', 'pass'])\ntotal = 42\n"
    _, result = _run(_payload(code))
    assert result["status"] == "ok"
    assert result["tests"][0]["passed"] is True


def test_agr_03_timeout_swallowed_as_base_exception_is_killed() -> None:
    code = (
        "while True:\n"
        "    try:\n"
        "        while True:\n"
        "            pass\n"
        "    except BaseException:\n"
        "        pass\n"
    )
    _, result = _run(_payload(code, time_limit=1))
    assert result["status"] == "code_error"
    assert result["error"] == "Vaqt tugadi (1 s)"
    assert [t["passed"] for t in result["tests"]] == [False, False]


def test_agr_03_test_timeout_and_visible_before_hidden_order_preserved() -> None:
    payload = _payload("total = 42")
    payload["tests"] = [
        {"step": "a", "kind": "hidden", "source": "def test_h(ns, params):\n    assert True\n"},
        {
            "step": "a",
            "kind": "visible",
            "source": "def test_v(ns, params):\n    while True: pass\n",
        },
    ]
    payload["time_limit"] = 1
    _, result = _run(payload)
    hidden, visible = result["tests"]  # so'rov tartibi saqlanadi
    assert hidden == {**hidden, "kind": "hidden", "passed": True, "name": "yashirin test 1"}
    assert visible == {**visible, "name": "test_v", "passed": False, "message": "Vaqt tugadi (1 s)"}


FD_CHECK = """
def test_no_leaked_devnull_fd(ns, params):
    import os
    extra = []
    for name in os.listdir("/proc/self/fd"):
        fd = int(name)
        if fd > 2 and os.path.realpath(f"/proc/self/fd/{fd}") == os.devnull:
            extra.append(fd)
    assert not extra, f"ochiq devnull FD: {extra}"
"""


def test_agr_03_sink_fd_closed_after_redirect() -> None:
    # #440: stdout/stderr /dev/null'ga yo'naltirilgach, `sink` FD'ning o'zi ochiq qolmaydi.
    payload = {
        "code": "total = 1",
        "params": {},
        "tests": [{"step": "fd", "kind": "visible", "source": FD_CHECK}],
    }
    _, result = _run(payload)
    assert result["status"] == "ok"
    assert result["tests"][0]["passed"] is True, result["tests"][0]["message"]
