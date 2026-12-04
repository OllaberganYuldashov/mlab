"""scripts/sync_status.py va docs/status/build.py: holat GitHub Milestones/Issues'dan (#267).

gh javobi soxta — tarmoqqa chiqilmaydi.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, path: Path) -> ModuleType:
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sync = _load("sync_status", ROOT / "scripts" / "sync_status.py")
build = _load("status_build", ROOT / "docs" / "status" / "build.py")
plan = _load("status_plan", ROOT / "docs" / "status" / "plan.py")


def _rest_issue(
    number: int,
    state: str = "open",
    labels: tuple[str, ...] = (),
    milestone: str | None = None,
    title: str | None = None,
    body: str = "",
) -> dict[str, Any]:
    return {
        "number": number,
        "title": title or f"Issue {number}",
        "state": state,
        "body": body,
        "labels": [{"name": n} for n in labels],
        "milestone": {"title": milestone, "number": 1} if milestone else None,
    }


def _milestone(
    number: int,
    title: str,
    state: str = "open",
    open_issues: int = 2,
    closed_issues: int = 5,
) -> dict[str, Any]:
    return {
        "number": number,
        "title": title,
        "state": state,
        "open_issues": open_issues,
        "closed_issues": closed_issues,
    }


def test_plan_has_no_hardcoded_github_issues() -> None:
    """#267: plan.py da GitHub issue ro'yxati yo'q — faqat issue'siz epiklar."""
    assert plan.EPICS
    assert all(not t["issue"] for t in plan.EPICS)
    assert plan.META["next_task"] == ""


@pytest.mark.parametrize(
    ("milestone", "labels", "expected"),
    [
        ("I3 — Avtobaholovchi va topshiriqlar", (), "I3"),
        ("UI — Dizayn tizimi", (), "UI"),
        ("R0 — Server va deploy", (), "I0"),
        (None, ("iter:I4", "release:R1"), "I4"),
        (None, ("iter:I2",), "I2"),
        (None, ("release:R0",), "I0"),
        (None, ("type:chore",), None),
        (None, ("report",), None),
    ],
)
def test_issue_iteration_prefers_milestone_then_labels(
    milestone: str | None, labels: tuple[str, ...], expected: str | None
) -> None:
    issue = _rest_issue(10, labels=labels, milestone=milestone)
    assert sync.issue_iteration(issue) == expected


def test_build_live_from_milestones_issues_and_pulls() -> None:
    issues = [
        _rest_issue(
            165,
            state="closed",
            labels=("iter:I3", "size:M"),
            title="[AGR-07] A11-A15 topshiriqlari",
            body="## Maqsad\nA11-A15 amaliy topshiriqlari.\n\n## Hajm\nsize:M",
        ),
        _rest_issue(
            167,
            state="open",
            labels=("status:ready", "iter:I3", "size:S"),
            milestone="I3 — Avtobaholovchi va topshiriqlar",
            title="[I3-19] I3 yakuni",
        ),
        _rest_issue(
            245,
            state="open",
            labels=("status:review", "size:M"),
            milestone="UI — Dizayn tizimi",
            title="[NFR-13] UI-02 Dizayn tizimi",
        ),
        _rest_issue(
            211,
            state="open",
            labels=("status:blocked", "status:ready", "size:M"),
            milestone="I3 — Avtobaholovchi va topshiriqlar",
            title="[AGR-05] Runner xavfi",
        ),
        _rest_issue(4, state="open", labels=("report",), title="Kunlik hisobotlar"),
        {**_rest_issue(210, labels=("iter:I3",)), "pull_request": {}},
    ]
    pulls = [
        {"number": 201, "title": "feat: labs", "body": "Closes #165", "merged_at": "2026-11-27"},
        {"number": 199, "title": "draft", "body": "fixes #165", "merged_at": None},
        {"number": 195, "title": "fix", "body": "Resolves #165", "merged_at": "2026-11-26"},
    ]
    milestones = [
        _milestone(2, "I3 — Avtobaholovchi va topshiriqlar", open_issues=2, closed_issues=20),
        _milestone(4, "UI — Dizayn tizimi", open_issues=5, closed_issues=1),
    ]

    live = sync.build_live(issues, pulls, milestones, "2026-12-03")
    assert live["as_of"] == "2026-12-03"
    assert live["next_task"] == "#167 [I3-19] I3 yakuni"
    assert [m["iteration"] for m in live["milestones"]] == ["I3", "UI"]

    by_issue = {t["issue"]: t for t in live["tasks"]}
    assert set(by_issue) == {"#165", "#167", "#211", "#245"}
    assert by_issue["#165"] == {
        "release": "R1",
        "iteration": "I3",
        "key": "#165",
        "issue": "#165",
        "title": "[AGR-07] A11-A15 topshiriqlari",
        "req": "AGR-07",
        "size": "M",
        "status": "done",
        "outcome": "A11-A15 amaliy topshiriqlari.",
        "pr": "#195, #201",
        "agent": "claude",
        "closed": "",
        "planned": "",
    }
    assert by_issue["#167"]["status"] == "ready"
    assert by_issue["#167"]["size"] == "S"
    assert by_issue["#245"]["status"] == "in_progress"
    assert by_issue["#245"]["iteration"] == "UI"
    assert by_issue["#211"]["status"] == "blocked"


def test_agent_and_closed_date() -> None:
    gem = _rest_issue(229, labels=("agent:gemini", "iter:I4"))
    old = {
        **_rest_issue(150, state="closed", labels=("iter:I3",)),
        "closed_at": "2026-11-28T20:30:00Z",
    }
    assert sync.issue_agent(gem) == "gemini"
    assert sync.issue_agent(old) == "claude"
    assert sync.closed_date(old) == "2026-11-29"  # UTC 20:30 → Toshkent 01:30 keyingi kun
    assert sync.closed_date(gem) == ""


def test_run_slots_follow_trigger_schedule() -> None:
    # 2026-12-05 shanba 12:00 Toshkent: yakshanba 03:23 da run yo'q (haftalik review).
    from datetime import datetime

    now = datetime(2026, 12, 5, 12, 0, tzinfo=sync.TZ)
    got = [s.strftime("%a %d %H:%M") for s in sync.run_slots(now)[:4]]
    assert got == ["Sat 05 23:23", "Sun 06 23:23", "Mon 07 03:23", "Mon 07 23:23"]


def test_plan_claude_runs_fills_runs_in_dispatcher_order() -> None:
    issues = [
        _rest_issue(233, labels=("status:ready", "agent:claude", "iter:I4", "size:S")),
        _rest_issue(211, labels=("status:ready", "agent:claude", "iter:I3", "size:M")),
        _rest_issue(228, labels=("status:ready", "agent:claude", "iter:I4", "size:M")),
        _rest_issue(278, labels=("status:ready", "agent:claude", "iter:I4", "size:M")),
        _rest_issue(230, labels=("status:blocked", "agent:claude", "iter:I4", "size:M")),
        _rest_issue(229, labels=("status:ready", "agent:gemini", "iter:I4", "size:S")),
        _rest_issue(300, labels=("agent:claude", "iter:I5", "size:M")),
    ]
    from datetime import datetime

    now = datetime(2026, 12, 4, 15, 0, tzinfo=sync.TZ)
    live = sync.build_live(issues, [], [], "2026-12-04", now)
    planned = {t["issue"]: t["planned"] for t in live["tasks"]}
    assert planned["#211"] == planned["#228"] == "2026-12-04 23:23"
    assert planned["#233"] == planned["#278"] == "2026-12-05 03:23"
    assert planned["#300"] == "2026-12-05 23:23"
    assert planned["#230"] == planned["#229"] == ""


def test_next_task_skips_day_run_and_handles_empty() -> None:
    issues = [
        _rest_issue(170, labels=("status:ready",)),
        _rest_issue(165, labels=("status:ready", "run:day")),
        _rest_issue(167, labels=("status:ready",)),
    ]
    assert sync.build_live(issues, [], [], "2026-12-03")["next_task"] == "#167 Issue 167"
    assert "yo'q" in sync.build_live([], [], [], "2026-12-03")["next_task"]


def test_closing_refs_ignores_plain_mentions() -> None:
    pr = {"number": 1, "title": "see #5", "body": "Relates to #6", "merged_at": "x"}
    assert sync.closing_refs([pr]) == {}


def test_build_merges_live_tasks_and_plan_epics() -> None:
    epics = [
        {
            "release": "R1",
            "iteration": "I5",
            "key": "E-I5-1",
            "issue": "",
            "title": "Baholash",
            "req": "GRD-01",
            "size": "",
            "status": "planned",
            "outcome": "100 ball",
            "pr": "",
        },
        {
            "release": "R1",
            "iteration": "I5",
            "key": "E-I5-2",
            "issue": "",
            "title": "Sertifikat",
            "req": "GRD-05",
            "size": "",
            "status": "planned",
            "outcome": "QR",
            "pr": "",
        },
    ]
    live = {
        "as_of": "2026-12-03",
        "next_task": "#167 X",
        "tasks": [
            {
                "release": "R1",
                "iteration": "I3",
                "key": "#165",
                "issue": "#165",
                "title": "Labs",
                "req": "AGR-07",
                "size": "M",
                "status": "done",
                "outcome": "",
                "pr": "#201",
            }
        ],
    }
    rows, meta = build.apply_live(epics, {"as_of": "2026-11-01", "next_task": ""}, live)
    assert [r["key"] for r in rows] == ["#165", "E-I5-1", "E-I5-2"]
    assert meta == {"as_of": "2026-12-03", "next_task": "#167 X"}

    computed = build.compute_rows(rows, plan.ITERATIONS)
    by_key = {r["key"]: r for r in computed}
    assert by_key["#165"]["points"] == 2
    i5_est = next(i["est_points"] for i in plan.ITERATIONS if i["iteration"] == "I5")
    assert by_key["E-I5-1"]["points"] + by_key["E-I5-2"]["points"] == i5_est


def test_manual_next_task_is_kept() -> None:
    _, meta = build.apply_live(
        [], {"as_of": "2026-11-01", "next_task": "qo'lda"}, {"next_task": "#1", "tasks": []}
    )
    assert meta == {"as_of": "2026-11-01", "next_task": "qo'lda"}


def test_main_uses_gh_and_writes_live(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls: list[str] = []
    monkeypatch.setattr(sync, "LIVE", tmp_path / "live.json")
    monkeypatch.setattr(sync, "repo_slug", lambda: ("o", "r"))

    def fake_fetch(
        owner: str, name: str
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
        calls.append(f"{owner}/{name}")
        return (
            [_rest_issue(5, state="closed", labels=("release:R0", "size:M"))],
            [],
            [_milestone(1, "R0 — Server va deploy", open_issues=0, closed_issues=1)],
        )

    monkeypatch.setattr(sync, "fetch", fake_fetch)

    class Done:
        returncode = 0

    monkeypatch.setattr(sync.subprocess, "run", lambda *a, **k: Done())
    assert sync.main([]) == 0
    written = (tmp_path / "live.json").read_text(encoding="utf-8")
    assert '"#5"' in written
    assert '"milestones"' in written
    assert calls == ["o/r"]
