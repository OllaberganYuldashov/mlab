"""Dashboard holatini GitHub Milestones va Issues'dan olib `build.py` ni chaqiradi (#267).

Reja va holatning yagona manbai — GitHub Milestones va Issues: `plan.py` da qo'lda yuritiladigan
task ro'yxati yo'q (faqat reliz/iteratsiya nomlari va hali issue ochilmagan epiklar).
Shu skript GitHub REST API (`gh api`) orqali barcha milestone, issue va yopiq PR'larni olib
`docs/status/live.json` ga yozadi, so'ng `docs/status/build.py` ni ishga tushiradi.
GraphQL emas, REST: Claude Code sessiyalarida `gh api graphql` bloklangan (2026-11-30).
Ishga tushirish: python3 scripts/sync_status.py  (--offline: gh'siz, mavjud live.json bilan build).
Tafsilot: docs/status/README.md.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
STATUS_DIR = ROOT / "docs" / "status"
LIVE = STATUS_DIR / "live.json"
TZ = ZoneInfo("Asia/Tashkent")

# Label → dashboard holati. Tartib muhim: bir nechta label bo'lsa birinchisi oladi.
LABEL_STATUS = (
    ("status:blocked", "blocked"),
    ("status:review", "in_progress"),
    ("status:in-progress", "in_progress"),
    ("status:ready", "ready"),
)

# Iteratsiya → reliz xaritasi (plan.ITERATIONS bilan mos).
ITERATION_RELEASE = {
    "I0": "R0",
    "I1": "R1",
    "I2": "R1",
    "I3": "R1",
    "I4": "R1",
    "UI": "R1",
    "I5": "R1",
    "KONTENT": "R1",
    "R2": "R2",
    "R3": "R3",
    "R4": "R4",
}

# Milestone sarlavhasi boshi → iteratsiya kodi ("R0 — Server va deploy" → "I0").
MILESTONE_PREFIX = re.compile(r"^([A-Za-z0-9]+)\b")
MILESTONE_ALIASES = {"R0": "I0"}

# PR sarlavhasi yoki tavsifidagi yopish kalit so'zlari: "Closes #165", "fixes #12, resolves #13".
CLOSING = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\b:?\s+#(\d+)", re.IGNORECASE)
REQ_PREFIX = re.compile(r"^\[([^\]]+)\]")
GOAL_HEADING = re.compile(r"^##\s+Maqsad\s*$", re.IGNORECASE)


def _gh_bin() -> str:
    found = shutil.which("gh")
    if found:
        return found
    win_default = Path(r"C:\Program Files\GitHub CLI\gh.exe")
    return str(win_default) if win_default.exists() else "gh"


def repo_slug() -> tuple[str, str]:
    url = subprocess.run(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", "config", "--get", "remote.origin.url"],  # noqa: S607
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    m = re.search(r"([^/:]+)/([^/]+?)(?:\.git)?$", url)
    if not m:
        raise SystemExit(f"Repo nomini aniqlab bo'lmadi: {url}")
    return m.group(1), m.group(2)


def gh_rest(path: str) -> list[dict[str, Any]]:
    """`gh api --paginate` — har sahifa elementlari bitta ro'yxatga (har qator bitta JSON)."""
    out = subprocess.run(
        [_gh_bin(), "api", "--paginate", path, "--jq", ".[]"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def closing_refs(pulls: list[dict[str, Any]]) -> dict[int, list[dict[str, Any]]]:
    """Issue raqami → uni yopadigan PR'lar ({number, merged}): PR sarlavhasi va tavsifidan."""
    refs: dict[int, list[dict[str, Any]]] = {}
    for pr in pulls:
        text = f"{pr.get('title') or ''}\n{pr.get('body') or ''}"
        for num in {int(n) for n in CLOSING.findall(text)}:
            refs.setdefault(num, []).append(
                {"number": pr["number"], "merged": bool(pr.get("merged_at"))}
            )
    return refs


def _label_names(issue: dict[str, Any]) -> set[str]:
    return {str(lbl["name"]) for lbl in issue.get("labels", [])}


def milestone_iteration(title: str) -> str | None:
    """Milestone sarlavhasidan iteratsiya kodi (`I3 — ...` → `I3`, `R0 — ...` → `I0`)."""
    match = MILESTONE_PREFIX.match(title.strip())
    if not match:
        return None
    code = MILESTONE_ALIASES.get(match.group(1).upper(), match.group(1).upper())
    return code if code in ITERATION_RELEASE else None


def issue_iteration(issue: dict[str, Any]) -> str | None:
    """Issue iteratsiyasi: avval Milestone, so'ng `iter:*` label'i, so'ng `release:R0` → `I0`."""
    ms = issue.get("milestone")
    if isinstance(ms, dict) and ms.get("title"):
        code = milestone_iteration(str(ms["title"]))
        if code:
            return code
    labels = _label_names(issue)
    for lbl in sorted(labels):
        if lbl.startswith("iter:"):
            code = lbl.split(":", 1)[1].upper()
            if code in ITERATION_RELEASE:
                return code
    if "release:R0" in labels:
        return "I0"
    return None


def issue_status(issue: dict[str, Any]) -> str:
    """Issue holati: yopiq → done, ochiq → status:* label'i yoki planned."""
    if str(issue.get("state", "")).lower() == "closed":
        return "done"
    labels = _label_names(issue)
    return next((status for label, status in LABEL_STATUS if label in labels), "planned")


def issue_size(issue: dict[str, Any]) -> str:
    labels = _label_names(issue)
    if "size:M" in labels:
        return "M"
    if "size:S" in labels:
        return "S"
    return ""


def issue_req(title: str) -> str:
    match = REQ_PREFIX.match(title.strip())
    return match.group(1).strip() if match else "—"


def issue_outcome(body: str | None) -> str:
    """Issue tavsifidagi `## Maqsad` ostidagi birinchi qator (qisqacha natija)."""
    if not body:
        return ""
    lines = body.splitlines()
    for idx, line in enumerate(lines):
        if GOAL_HEADING.match(line.strip()):
            for nxt in lines[idx + 1 :]:
                text = nxt.strip()
                if text.startswith("#"):
                    break
                if text:
                    return text[:140]
            break
    return ""


def merged_prs(refs: list[dict[str, Any]]) -> str:
    return ", ".join(f"#{n}" for n in sorted({r["number"] for r in refs if r.get("merged")}))


def next_task(issues: list[dict[str, Any]]) -> str:
    """Eng kichik raqamli status:ready ochiq issue (`run:day` olganlari tashlanadi)."""
    free = [
        i
        for i in issues
        if str(i.get("state", "")).lower() == "open"
        and "status:ready" in _label_names(i)
        and "run:day" not in _label_names(i)
    ]
    if not free:
        return "status:ready issue yo'q — backlog ko'rib chiqiladi"
    first = min(free, key=lambda n: int(n["number"]))
    return f"#{first['number']} {first['title']}"


def build_live(
    issues: list[dict[str, Any]],
    pulls: list[dict[str, Any]],
    milestones: list[dict[str, Any]],
    today: str,
) -> dict[str, Any]:
    """GitHub REST javoblaridan `live.json` tuzilmasini yig'adi (reja + holat bitta manbada)."""
    real_issues = [i for i in issues if "pull_request" not in i]
    refs = closing_refs(pulls)

    tasks: list[dict[str, str]] = []
    for issue in sorted(real_issues, key=lambda item: int(item["number"])):
        iteration = issue_iteration(issue)
        if iteration is None:
            continue
        number = int(issue["number"])
        title = str(issue["title"])
        tasks.append(
            {
                "release": ITERATION_RELEASE[iteration],
                "iteration": iteration,
                "key": f"#{number}",
                "issue": f"#{number}",
                "title": title,
                "req": issue_req(title),
                "size": issue_size(issue),
                "status": issue_status(issue),
                "outcome": issue_outcome(issue.get("body")),
                "pr": merged_prs(refs.get(number, [])),
            }
        )

    ms_rows = [
        {
            "number": int(m["number"]),
            "title": str(m["title"]),
            "iteration": milestone_iteration(str(m["title"])) or "",
            "state": str(m["state"]),
            "open_issues": int(m.get("open_issues", 0)),
            "closed_issues": int(m.get("closed_issues", 0)),
        }
        for m in sorted(milestones, key=lambda item: int(item["number"]))
    ]

    return {
        "as_of": today,
        "next_task": next_task(real_issues),
        "milestones": ms_rows,
        "tasks": tasks,
    }


def fetch(
    owner: str, name: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    base = f"repos/{owner}/{name}"
    issues = gh_rest(f"{base}/issues?state=all&per_page=100")
    pulls = gh_rest(f"{base}/pulls?state=closed&per_page=100")
    milestones = gh_rest(f"{base}/milestones?state=all&per_page=100")
    return issues, pulls, milestones


def main(argv: list[str]) -> int:
    if "--offline" not in argv:
        owner, name = repo_slug()
        issues, pulls, milestones = fetch(owner, name)
        live = build_live(issues, pulls, milestones, datetime.now(TZ).date().isoformat())
        LIVE.write_text(json.dumps(live, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(
            f"live.json: {len(live['tasks'])} issue, {len(live['milestones'])} milestone, "
            f"keyingi: {live['next_task']}"
        )
    return subprocess.run([sys.executable, str(STATUS_DIR / "build.py")], check=False).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
