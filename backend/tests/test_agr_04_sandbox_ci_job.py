"""AGR-03/AGR-04 (#214): CI'da haqiqiy sandbox zanjiri sinaladi.

`ci.yml` dagi `sandbox` job'i image'larni build qiladi, har lab yechimini launcher orqali
tekshiradi (100 ball, bo'sh kod — yashirin testlar o'tmaydi) va image'ga hujum testlarini
(tarmoq, xotira, fork bomb) ishga tushiradi.
Job faqat sandbox zanjiriga tegishli fayllar o'zgarganda ishlaydi (CI-BUDGET).
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CI = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))


def _filter_regex() -> str:
    script = next(
        s["run"] for s in CI["jobs"]["changes"]["steps"] if s.get("id") == "f"
    )  # Qaysi tomon o'zgargan
    line = next(x for x in script.splitlines() if x.strip().startswith('echo "sandbox='))
    match = re.search(r"has '([^']+)'", line)
    assert match, line
    return match.group(1)


def _commands() -> str:
    return "\n".join(s.get("run", "") for s in CI["jobs"]["sandbox"]["steps"])


def test_agr_04_sandbox_job_depends_on_changes_filter() -> None:
    job = CI["jobs"]["sandbox"]
    assert job["needs"] == "changes"
    assert "needs.changes.outputs.sandbox == 'true'" in job["if"]
    assert CI["jobs"]["changes"]["outputs"]["sandbox"] == "${{ steps.f.outputs.sandbox }}"
    assert job["timeout-minutes"] <= 30


def test_agr_04_sandbox_filter_covers_chain_only() -> None:
    pattern = re.compile(_filter_regex())
    for path in (
        "sandbox/runner.py",
        "sandbox/Dockerfile",
        "sandbox/launcher.py",
        "backend/apps/grading/sandbox.py",
        "backend/apps/grading/solutions.py",
        "content/labs/A01-pandas-numpy/assignment.yaml",
        "content/datasets/iris.csv",
        ".github/workflows/ci.yml",
    ):
        assert pattern.search(path), path
    for path in ("frontend/src/App.tsx", "backend/apps/accounts/views.py", "docs/PROGRESS.md"):
        assert not pattern.search(path), path


def test_agr_04_sandbox_job_builds_image_and_runs_real_chain() -> None:
    steps = CI["jobs"]["sandbox"]["steps"]
    builds = {
        s["with"]["file"]: s["with"] for s in steps if "build-push-action" in s.get("uses", "")
    }
    assert builds["sandbox/Dockerfile"]["tags"] == "mlab-sandbox:ci"
    assert builds["sandbox/launcher.Dockerfile"]["tags"] == "mlab-sandbox-launcher:ci"
    assert all(
        b["load"] is True and b["cache-from"].startswith("type=gha") for b in builds.values()
    )
    commands = _commands()
    assert "pytest ../sandbox/tests" in commands
    assert "-e SANDBOX_IMAGE=mlab-sandbox:ci" in commands
    assert "-e SANDBOX_LAUNCHER_TOKEN " in commands  # #490: launcher va check bir xil token
    assert "-v /var/run/docker.sock:/var/run/docker.sock mlab-sandbox-launcher:ci" in commands
    # to'liq zanjir: yechimlar launcher orqali, --lab cheklovisiz (har lab, har variant)
    line = next(x for x in commands.splitlines() if "check_lab_solutions" in x)
    assert "--launcher http://127.0.0.1:8080" in line
    assert "--lab" not in line
    env = CI["jobs"]["sandbox"]["env"]
    assert env["SANDBOX_IMAGE"] == "mlab-sandbox:ci"
    assert len(env["SANDBOX_LAUNCHER_TOKEN"]) >= 32  # launcher `check_token` (#490)
