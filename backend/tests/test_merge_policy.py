"""#278: `scripts/merge_policy.py` — Actions auto-merge qarori (sof funksiya) va workflow tuzilmasi.

Tarmoqqa chiqilmaydi: PR, run va check-run'lar — soxta lug'atlar (GitHub REST javobi shaklida).
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SHA = "a" * 40


def _load() -> ModuleType:
    path = ROOT / "scripts" / "merge_policy.py"
    spec = importlib.util.spec_from_file_location("merge_policy", path)
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["merge_policy"] = module
    spec.loader.exec_module(module)
    return module


mp = _load()


def _pr(**over: Any) -> dict[str, Any]:
    pr: dict[str, Any] = {
        "number": 7,
        "state": "open",
        "draft": False,
        "mergeable": True,
        "head": {"ref": "claude/278-auto-merge", "sha": SHA},
        "base": {"ref": "main"},
        "labels": [],
    }
    pr.update(over)
    return pr


def _run(name: str, conclusion: str | None = "success", **over: Any) -> dict[str, Any]:
    run = {
        "name": name,
        "head_sha": SHA,
        "status": "completed" if conclusion else "in_progress",
        "conclusion": conclusion,
        "created_at": "2026-12-08T10:00:00Z",
    }
    run.update(over)
    return run


def _check(name: str, conclusion: str | None = "success", **over: Any) -> dict[str, Any]:
    check = {
        "name": name,
        "status": "completed" if conclusion else "in_progress",
        "conclusion": conclusion,
        "started_at": "2026-12-08T10:00:00Z",
    }
    check.update(over)
    return check


GREEN_RUNS = [_run(n) for n in ("merge-gate", "ci", "secret-scan")]
GREEN_CHECKS = [_check(n) for n in ("merge-gate", "backend", "frontend", "gitleaks", "changes")]


def decide(pr: dict[str, Any] | None = None, **kw: Any) -> Any:
    kw.setdefault("runs", GREEN_RUNS)
    kw.setdefault("check_runs", GREEN_CHECKS)
    return mp.decide(pr or _pr(), kw.pop("runs"), kw.pop("check_runs"), **kw)


def test_merge_policy_all_green_merges() -> None:
    decision = decide()
    assert decision.action == "merge"
    assert "aaaaaaa" in decision.reason


@pytest.mark.parametrize(
    ("pr", "reason"),
    [
        (_pr(state="closed"), "ochiq emas"),
        (_pr(draft=True), "draft"),
        (_pr(head={"ref": "feature/x", "sha": SHA}), "branch qoidasi"),
        (_pr(head={"ref": "main", "sha": SHA}), "branch qoidasi"),
        (_pr(base={"ref": "release"}), "branch qoidasi"),
        (_pr(head={"ref": "gemini/317-ui", "sha": SHA}), "reviewed:claude"),
        (_pr(labels=[{"name": "needs:owner"}]), "needs:owner"),
        (_pr(labels=[{"name": "hold"}]), "hold"),
        (_pr(labels=[{"name": "alert:red-light"}]), "alert:red-light"),
        (_pr(labels=[{"name": "alert:main-guard"}]), "alert:main-guard"),
        (_pr(mergeable=False), "konflikt"),
    ],
)
def test_merge_policy_pr_conditions_stop(pr: dict[str, Any], reason: str) -> None:
    decision = decide(pr)
    assert decision.action == "stop"
    assert reason in decision.reason


def test_merge_policy_reviewed_gemini_pr_and_unknown_mergeable_pass() -> None:
    gemini = _pr(head={"ref": "gemini/317-ui", "sha": SHA}, labels=[{"name": "reviewed:claude"}])
    assert decide(gemini).action == "merge"
    # mergeable=None — GitHub hali hisoblamagan: skript kabi to'xtatmaydi (merge `sha` bilan).
    assert decide(_pr(mergeable=None)).action == "merge"


@pytest.mark.parametrize("missing", ["merge-gate", "ci", "secret-scan"])
def test_merge_policy_waits_for_missing_or_running_required_workflow(missing: str) -> None:
    runs = [r for r in GREEN_RUNS if r["name"] != missing]
    assert decide(runs=runs).action == "wait"
    assert decide(runs=[*runs, _run(missing, None)]).action == "wait"


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "timed_out", "skipped"])
def test_merge_policy_required_workflow_must_be_success(conclusion: str) -> None:
    runs = [*GREEN_RUNS[:2], _run("secret-scan", conclusion)]
    decision = decide(runs=runs)
    assert decision.action == "stop"
    assert f"secret-scan({conclusion})" in decision.reason


def test_merge_policy_latest_run_wins() -> None:
    # merge-gate avval qizil (needs:owner), label olingach yashil — oxirgisi hisoblanadi.
    old = _run("merge-gate", "failure", created_at="2026-12-08T09:00:00Z")
    assert decide(runs=[old, *GREEN_RUNS]).action == "merge"
    new_red = _run("merge-gate", "failure", created_at="2026-12-08T11:00:00Z")
    assert decide(runs=[*GREEN_RUNS, new_red]).action == "stop"


def test_merge_policy_ignores_runs_for_other_commits() -> None:
    other = [_run(n, head_sha="b" * 40) for n in ("merge-gate", "ci", "secret-scan")]
    assert decide(runs=other).action == "wait"


def test_merge_policy_other_checks_must_finish_green() -> None:
    assert decide(check_runs=[*GREEN_CHECKS, _check("e2e", None)]).action == "wait"
    decision = decide(check_runs=[*GREEN_CHECKS, _check("e2e", "failure")])
    assert (decision.action, decision.reason) == ("stop", "qizil tekshiruvlar: e2e")
    for ok in ("skipped", "neutral"):
        assert decide(check_runs=[*GREEN_CHECKS, _check("sandbox", ok)]).action == "merge"
    # Qayta ishga tushirilgan check: faqat eng oxirgisi
    rerun = [
        _check("e2e", "failure", started_at="2026-12-08T09:00:00Z"),
        _check("e2e", "success", started_at="2026-12-08T10:30:00Z"),
    ]
    assert decide(check_runs=[*GREEN_CHECKS, *rerun]).action == "merge"


def test_merge_policy_does_not_wait_for_its_own_check() -> None:
    assert decide(check_runs=[*GREEN_CHECKS, _check("auto-merge", None)]).action == "merge"


def test_merge_policy_failure_beats_pending() -> None:
    runs = [_run("merge-gate", "failure"), _run("ci", None), _run("secret-scan")]
    assert decide(runs=runs).action == "stop"


@pytest.mark.parametrize("path", sorted(mp.SELF_PROTECTED))
def test_merge_policy_never_auto_merges_changes_to_itself(path: str) -> None:
    decision = decide(files=["backend/x.py", path])
    assert decision.action == "stop"
    assert path in decision.reason
    assert decide(files=["backend/x.py"]).action == "merge"


# --- Qizil chiroq ---


def test_merge_policy_red_light_blocks_normal_pr() -> None:
    decision = decide(red_issues=[42])
    assert decision.action == "stop"
    assert "#42" in decision.reason


def test_merge_policy_red_light_rollback_needs_owner_permission() -> None:
    rollback = _pr(head={"ref": "claude/rollback-good-2026-12-07", "sha": SHA})
    assert decide(rollback, red_issues=[42]).action == "stop"
    assert decide(rollback, red_issues=[42], owner_permission=True).action == "merge"
    # Ruxsat boshqa shartlarni bekor qilmaydi
    blocked = {**rollback, "labels": [{"name": "hold"}]}
    assert decide(blocked, red_issues=[42], owner_permission=True).action == "stop"


def test_merge_policy_owner_permission_comment() -> None:
    owner = "OllaberganYuldashov"
    yes = [{"user": {"login": "ollaberganyuldashov"}, "body": "Ko'rdim.\n  Ruxsat: B"}]
    assert mp.owner_permitted(yes, owner)
    others = [
        {"user": {"login": "claude-bot"}, "body": "Ruxsat: B"},  # egasi emas
        {"user": {"login": owner}, "body": "Ruxsat berasizmi?"},  # "Ruxsat:" qatori yo'q
        {"user": {"login": owner}, "body": "Men: Ruxsat: B"},  # qator boshida emas
        {"user": None, "body": "Ruxsat: A"},
    ]
    assert not mp.owner_permitted(others, owner)


# --- Skript bilan bir xil mantiq ---


def test_merge_policy_matches_merge_if_green_script() -> None:
    sh = (ROOT / "scripts" / "merge-if-green.sh").read_text(encoding="utf-8")
    required = re.search(r"^REQUIRED=\(([^)]*)\)", sh, re.MULTILINE)
    assert required
    assert tuple(required.group(1).split()) == mp.REQUIRED
    for label in mp.BLOCKING_LABELS:
        assert f'. == "{label}"' in sh
    assert f'startswith("{mp.BLOCKING_PREFIX}")' in sh
    assert all(f'"$head_ref" == {p}*' in sh for p in mp.BRANCH_PREFIXES)
    assert f"{mp.ROLLBACK_PREFIX}*" in sh
    assert f'.name == "{mp.GEMINI_REVIEW_LABEL}"' in sh
    assert 'IN("success","skipped","neutral")' in sh
    assert set(mp.OK_CONCLUSIONS) == {"success", "skipped", "neutral"}
    assert "Ruxsat:" in sh


# --- CLI (gh soxta) ---


def test_merge_policy_cli_prints_decision(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    replies = {
        "repos/o/r/issues?state=open&labels=alert:red-light&per_page=10": [
            {"number": 5, "pull_request": {}}  # PR — qizil chiroq issue'si emas
        ],
        "repos/o/r/pulls/7": _pr(),
        f"repos/o/r/actions/runs?head_sha={SHA}&per_page=100": {"workflow_runs": GREEN_RUNS},
        f"repos/o/r/commits/{SHA}/check-runs?per_page=100": {"check_runs": GREEN_CHECKS},
        "repos/o/r/pulls/7/files?per_page=100&page=1": [
            {"filename": "backend/a.py"},
            {"filename": "scripts/new.py", "previous_filename": "scripts/merge_policy.py"},
        ],
    }
    monkeypatch.setattr(mp, "_gh", lambda path: replies[path])
    assert mp.main(["--repo", "o/r", "7"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["pr"] == 7
    assert out["sha"] == SHA
    # nomi o'zgartirilgan siyosat fayli ham ushlanadi (previous_filename)
    assert out["action"] == "stop"
    assert "scripts/merge_policy.py" in out["reason"]


def test_merge_policy_cli_rejects_bad_repo() -> None:
    with pytest.raises(SystemExit):
        mp.main(["--repo", "o/r; rm -rf /", "7"])


# --- Workflow tuzilmasi ---

WF = yaml.safe_load((ROOT / ".github" / "workflows" / "auto-merge.yml").read_text(encoding="utf-8"))


def test_auto_merge_workflow_triggers_and_permissions() -> None:
    on = WF[True]  # YAML 1.1: `on` kaliti True bo'lib o'qiladi
    assert sorted(on["workflow_run"]["workflows"]) == sorted(mp.REQUIRED)
    assert on["workflow_run"]["types"] == ["completed"]
    assert set(on["pull_request_target"]["types"]) == {"labeled", "unlabeled"}
    assert "pull_request" not in on  # PR o'z workflow nusxasi bilan ishlamasin
    # O'qish tokeni faqat read: merge yolg'iz AUTO_MERGE_TOKEN bilan
    assert set(WF["permissions"].values()) == {"read"}
    assert WF["concurrency"]["cancel-in-progress"] is False


def test_auto_merge_workflow_runs_trusted_code_only() -> None:
    job = WF["jobs"]["merge"]
    assert job["name"] in mp.SELF_CHECKS
    assert "claude/" in job["if"]
    assert "gemini/" in job["if"]
    assert "github.event.workflow_run.event == 'pull_request'" in job["if"]
    checkout = job["steps"][0]
    assert checkout["uses"].startswith("actions/checkout@")
    assert checkout["with"]["ref"] == "${{ github.event.repository.default_branch }}"
    assert checkout["with"]["persist-credentials"] is False
    text = (ROOT / ".github" / "workflows" / "auto-merge.yml").read_text(encoding="utf-8")
    assert "head.sha" not in text  # PR commit'i checkout qilinmaydi
    assert "head_sha" not in text


def test_auto_merge_workflow_merges_with_checked_sha_and_secret() -> None:
    decide_step, merge_step = WF["jobs"]["merge"]["steps"][1:]
    assert "scripts/merge_policy.py" in decide_step["run"]
    assert decide_step["env"]["GH_TOKEN"] == "${{ github.token }}"
    assert merge_step["env"]["GH_TOKEN"] == "${{ secrets.AUTO_MERGE_TOKEN }}"
    run = merge_step["run"]
    assert 'select(.action == "merge")' in run
    assert '-f sha="$sha"' in run
    assert "merge_method=merge" in run
    assert "exit 0" in run  # token yo'q — xato emas, zaxira skript
