"""AGR-07 (I3-15): kontent yechimlari tekshiruvi — har variantda yechim barcha testlardan o'tadi.

Yechim `sandbox/runner.py` orqali alohida jarayonda bajariladi (Django jarayonida emas, AGR-03).
Bu testda faqat standart kutubxona bilan topshiriq (CI backend muhitida pandas yo'q); haqiqiy
A01-A05 yechimlari sandbox paketlari bilan: `manage.py check_lab_solutions ../content --python ...`.
"""

from __future__ import annotations

import json
import secrets
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
from pathlib import Path
from typing import Any

import pytest
from django.core.management import CommandError, call_command

from apps.grading.solutions import Failure, Runner, check_labs, launcher_runner, local_runner

TOKEN = secrets.token_urlsafe(32)  # #490: soxta launcher tokeni

ASSIGNMENT = """code: A01
title: Yig'indi
topic: M01
statement: |
  `total` ga {n} * 2 ni yozing.
steps:
  - key: total
    title: Yig'indi
    points: 100
"""


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def root(tmp_path: Path) -> Path:
    lab = "labs/A01-yigindi"
    _write(tmp_path, f"{lab}/assignment.yaml", ASSIGNMENT)
    for level in ("basic", "medium", "advanced"):
        for n in range(1, 6):
            _write(tmp_path, f"{lab}/variants/{level}-{n}.yaml", f"params:\n  n: {n * 10}\n")
    _write(
        tmp_path,
        f"{lab}/tests/visible/total.py",
        "def test_bor(ns, params):\n    assert 'total' in ns, 'total yo`q'\n",
    )
    _write(
        tmp_path,
        f"{lab}/tests/hidden/total.py",
        "def test_qiymat(ns, params):\n    assert ns['total'] == params['n'] * 2\n",
    )
    _write(tmp_path, f"{lab}/solutions/solution.py", "total = {n} * 2\n")
    (tmp_path / "datasets").mkdir()
    return tmp_path


def _run(root: Path) -> tuple[int, list[Failure]]:
    return check_labs(root, local_runner(sys.executable, root / "datasets"))


def test_agr_07_good_solution_passes_every_variant(root: Path) -> None:
    assert _run(root) == (15, [])


def test_agr_07_wrong_solution_is_reported_per_variant(root: Path) -> None:
    _write(root, "labs/A01-yigindi/solutions/solution.py", "total = {n} * 3\n")
    checked, failures = _run(root)
    assert checked == 15
    assert len(failures) == 15
    assert "total/test_qiymat" in str(failures[0])


def test_agr_07_level_specific_solution_and_missing_file(root: Path) -> None:
    _write(root, "labs/A01-yigindi/solutions/advanced.py", "total = 0\n")  # daraja fayli ustun
    (root / "labs/A01-yigindi/solutions/solution.py").unlink()
    _write(root, "labs/A01-yigindi/solutions/basic.py", "total = {n} * 2\n")
    checked, failures = _run(root)
    reasons = {(f.variant.split("-")[0], f.reason.split(":")[0]) for f in failures}
    assert ("medium", "yechim fayli yo'q (solutions/)") in reasons
    assert any(v == "advanced" for v, _ in reasons)
    assert not any(f.variant.startswith("basic") for f in failures)
    assert checked == 10


def test_agr_07_vacuous_hidden_test_is_caught(root: Path) -> None:
    _write(
        root,
        "labs/A01-yigindi/tests/hidden/total.py",
        "def test_har_doim(ns, params):\n    assert True\n",
    )
    _, failures = _run(root)
    assert [f.reason for f in failures] == ["bo'sh kod bilan 1 ta yashirin test o'tdi"]


def test_agr_07_sample_wrong_solution_must_fail_hidden_test(root: Path) -> None:
    """`solutions/wrong.py` — noto'g'ri yechim: kamida bitta yashirin test yiqilishi shart."""
    _write(root, "labs/A01-yigindi/solutions/wrong.py", "total = {n} * 3\n")
    assert _run(root) == (15, [])
    _write(root, "labs/A01-yigindi/solutions/wrong.py", "total = {n} * 2\n")
    _, failures = _run(root)
    assert [f.reason for f in failures] == [
        "noto'g'ri yechim (wrong.py) barcha yashirin testlardan o'tdi"
    ]


def test_agr_07_independent_wrong_solution_is_checked(root: Path) -> None:
    ind = "labs/A01-yigindi/independent"
    _write(
        root,
        f"{ind}/task.yaml",
        "statement: '`double` ga {n} * 4 ni yozing.'\n"
        "steps:\n  - key: double\n    title: To'rt barobar\n    points: 100\n",
    )
    _write(
        root,
        f"{ind}/tests/hidden/double.py",
        "def test_qiymat(ns, params):\n    assert ns['double'] == params['n'] * 4\n",
    )
    _write(root, f"{ind}/solutions/solution.py", "double = {n} * 4\n")
    _write(root, f"{ind}/solutions/wrong.py", "double = {n} * 4\n")
    _, failures = _run(root)
    assert [(f.variant, f.reason) for f in failures] == [
        (
            "independent/advanced-1",
            "noto'g'ri yechim (wrong.py) barcha yashirin testlardan o'tdi",
        )
    ]
    _write(root, f"{ind}/solutions/wrong.py", "double = {n} * 2\n")
    assert _run(root) == (15, [])


def test_agr_07_runner_crash_is_a_failure(root: Path, tmp_path: Path) -> None:
    broken = tmp_path / "python-broken"
    broken.write_text("#!/bin/sh\necho xato >&2\nexit 3\n")
    broken.chmod(0o755)
    checked, failures = check_labs(root, local_runner(str(broken), root / "datasets"))
    assert checked == 15
    assert failures[0].reason.startswith("runner_failed")


def test_agr_07_command_ok_and_error(root: Path) -> None:
    from io import StringIO

    out = StringIO()
    call_command("check_lab_solutions", str(root), "--python", sys.executable, stdout=out)
    assert "OK: 15 ta variant" in out.getvalue()
    call_command(
        "check_lab_solutions",
        str(root),
        "--python",
        sys.executable,
        "--lab",
        "A99",
        stdout=StringIO(),
    )
    _write(root, "labs/A01-yigindi/solutions/solution.py", "total = -1\n")
    with pytest.raises(CommandError, match="15 ta xato"):
        call_command(
            "check_lab_solutions",
            str(root),
            "--python",
            sys.executable,
            stdout=StringIO(),
            stderr=StringIO(),
        )


def _fake_launcher(run: Runner) -> tuple[ThreadingHTTPServer, str]:
    """Haqiqiy launcher o'rnida: `POST /run` ni lokal runner'ga uzatadi (HTTP qatlami haqiqiy)."""

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            if self.headers.get("Authorization") != f"Bearer {TOKEN}":  # #490: launcher kabi
                self.send_response(401)
                self.end_headers()
                return
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            body = json.dumps(run(payload)).encode()
            self.send_response(200 if self.path == "/run" else 404)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


def test_agr_04_launcher_runner_checks_through_http(root: Path, settings: Any) -> None:
    settings.SANDBOX_LAUNCHER_TOKEN = TOKEN
    server, url = _fake_launcher(local_runner(sys.executable, root / "datasets"))
    try:
        checked, failures = check_labs(root, launcher_runner(url, TOKEN))
        assert (checked, failures) == (15, [])
        out = StringIO()
        call_command("check_lab_solutions", str(root), "--launcher", url, stdout=out)
        assert "OK: 15 ta variant" in out.getvalue()
    finally:
        server.shutdown()
        server.server_close()


def test_agr_03_490_check_command_requires_launcher_token(root: Path, settings: Any) -> None:
    settings.SANDBOX_LAUNCHER_TOKEN = ""
    with pytest.raises(CommandError, match="SANDBOX_LAUNCHER_TOKEN"):
        call_command("check_lab_solutions", str(root), "--launcher", "http://127.0.0.1:9")


def test_agr_04_launcher_unavailable_is_a_failure(root: Path) -> None:
    checked, failures = check_labs(root, launcher_runner("http://127.0.0.1:9/", TOKEN), only="A01")
    assert checked > 0
    assert failures
    assert failures[0].reason.startswith("runner_failed: launcher:")
