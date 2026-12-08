"""Avtomatik merge siyosati (#278): PR'ni hozir merge qilish mumkinmi — sof funksiya `decide()`.

`.github/workflows/auto-merge.yml` shu faylni main'dagi nusxadan ishga tushiradi (PR kodi emas)
va qaror `merge` bo'lsa PR'ni aynan tekshirilgan `sha` bilan merge qiladi. Shartlar
`scripts/merge-if-green.sh` (qo'lda/zaxira yo'l) bilan bir xil — test ikkalasini solishtiradi:

- PR ochiq, draft emas, branch `claude/` yoki `gemini/`, base `main`;
- Gemini PR'i — `reviewed:claude` label'i bilan (AGENTS.md);
- `needs:owner`, `hold` va `alert:*` label'lari yo'q; PR main bilan konfliktsiz;
- ochiq `alert:red-light` bo'lsa — faqat `claude/rollback-*` va egasining "Ruxsat: ..." izohi bilan;
- shu commit uchun `merge-gate`, `ci`, `secret-scan` workflow'larining oxirgi run'i — `success`;
- shu commit'dagi boshqa barcha check-run'lar tugagan va qizil emas (o'z `auto-merge` check'idan
  tashqari);
- qo'shimcha (skriptda yo'q): PR siyosatning o'zini (`SELF_PROTECTED`) o'zgartirmaydi — bunday PR'ni
  egasi merge qiladi (merge-gate `PROTECTED` ro'yxatini faqat egasi kengaytira oladi).

Qarorlar: `merge` — hammasi yashil; `wait` — tekshiruvlar hali tugamagan (keyingi hodisa qayta
baholaydi); `stop` — merge yo'q (sabab bilan). Faqat stdlib + `gh api` (REST).

Ishga tushirish (workflow ichida; qo'lda ham bo'ladi, faqat o'qiydi):
    python3 scripts/merge_policy.py --repo OWNER/REPO 123 [124 ...]
Har PR uchun bir qator JSON: {"pr", "action", "reason", "sha"}.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any

REQUIRED = ("merge-gate", "ci", "secret-scan")
BLOCKING_LABELS = ("needs:owner", "hold")
BLOCKING_PREFIX = "alert:"
BRANCH_PREFIXES = ("claude/", "gemini/")
ROLLBACK_PREFIX = "claude/rollback-"
GEMINI_REVIEW_LABEL = "reviewed:claude"
SELF_PROTECTED = frozenset({"scripts/merge_policy.py", ".github/workflows/auto-merge.yml"})
SELF_CHECKS = frozenset({"auto-merge"})  # o'z check-run'imiz — uni kutsak, hech qachon tugamaydi
OK_CONCLUSIONS = frozenset({"success", "skipped", "neutral"})
_PERMISSION = re.compile(r"^\s*Ruxsat:", re.MULTILINE)


@dataclass(frozen=True)
class Decision:
    action: str  # merge | wait | stop
    reason: str


def _stop(reason: str) -> Decision:
    return Decision("stop", reason)


def owner_permitted(comments: Iterable[Mapping[str, Any]], owner: str) -> bool:
    """Qizil chiroq: egasi izohlaridan birida "Ruxsat: ..." qatori bormi (skriptdagi kabi)."""
    for comment in comments:
        login = str((comment.get("user") or {}).get("login", ""))
        if login.lower() == owner.lower() and _PERMISSION.search(str(comment.get("body") or "")):
            return True
    return False


def _latest(items: Iterable[Mapping[str, Any]], key: str) -> dict[str, Mapping[str, Any]]:
    """Bir xil nomlilardan eng oxirgisi (`key` — ISO vaqt; leksikografik tartib = vaqt tartibi)."""
    latest: dict[str, Mapping[str, Any]] = {}
    for item in items:
        name = str(item.get("name"))
        if name not in latest or str(item.get(key) or "") >= str(latest[name].get(key) or ""):
            latest[name] = item
    return latest


def decide(
    pr: Mapping[str, Any],
    runs: Sequence[Mapping[str, Any]],
    check_runs: Sequence[Mapping[str, Any]],
    *,
    files: Sequence[str] = (),
    red_issues: Sequence[int] = (),
    owner_permission: bool = False,
) -> Decision:
    """PR'ni hozir merge qilish mumkinmi. Tarmoqqa chiqmaydi — barcha ma'lumot argumentlarda.

    `runs` — shu `head.sha` uchun workflow run'lari, `check_runs` — shu commit'ning check-run'lari,
    `files` — PR o'zgartirgan fayllar (eski nomlari ham).
    """
    head_ref = str(pr["head"]["ref"])
    if red_issues:
        if not head_ref.startswith(ROLLBACK_PREFIX):
            issues = " ".join(f"#{n}" for n in red_issues)
            return _stop(
                f"qizil holat ({issues}): faqat ruxsat berilgan tiklash PR'i merge qilinadi"
            )
        if not owner_permission:
            return _stop('qizil holat: egasining "Ruxsat: ..." izohi yo\'q')

    if pr.get("state") != "open":
        return _stop(f"PR ochiq emas ({pr.get('state')})")
    if pr.get("draft"):
        return _stop("PR draft")
    if not head_ref.startswith(BRANCH_PREFIXES) or pr["base"]["ref"] != "main":
        return _stop(f"branch qoidasi buzilgan: {head_ref} -> {pr['base']['ref']}")
    labels = [str(label["name"]) for label in pr.get("labels") or []]
    if head_ref.startswith("gemini/") and GEMINI_REVIEW_LABEL not in labels:
        return _stop(f"Gemini PR'i: {GEMINI_REVIEW_LABEL} label'i yo'q")
    bad = [n for n in labels if n in BLOCKING_LABELS or n.startswith(BLOCKING_PREFIX)]
    if bad:
        return _stop("taqiqlovchi label'lar: " + ",".join(bad))
    if pr.get("mergeable") is False:
        return _stop("PR main bilan konflikt")
    own = sorted(SELF_PROTECTED.intersection(files))
    if own:
        return _stop("merge siyosati fayllari o'zgargan (egasi merge qiladi): " + ", ".join(own))

    sha = str(pr["head"]["sha"])
    pending = False
    failed: list[str] = []
    latest_runs = _latest((r for r in runs if r.get("head_sha", sha) == sha), "created_at")
    for name in REQUIRED:
        run = latest_runs.get(name)
        if run is None or run.get("status") != "completed":
            pending = True
        elif run.get("conclusion") != "success":
            failed.append(f"{name}({run.get('conclusion')})")
    for name, check in sorted(_latest(check_runs, "started_at").items()):
        if name in SELF_CHECKS:
            continue
        if check.get("status") != "completed":
            pending = True
        elif check.get("conclusion") not in OK_CONCLUSIONS:
            failed.append(name)

    if failed:
        return _stop("qizil tekshiruvlar: " + " ".join(failed))
    if pending:
        return Decision("wait", "tekshiruvlar hali tugamagan")
    return Decision("merge", f"hamma tekshiruv yashil ({sha[:7]})")


# --- GitHub'dan ma'lumot (faqat o'qish) ---


def _gh(path: str) -> Any:
    out = subprocess.run(  # noqa: S603 — argumentlar ro'yxat, shell yo'q
        ["gh", "api", path],  # noqa: S607
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return json.loads(out)


def evaluate(repo: str, number: int) -> dict[str, Any]:
    owner = repo.split("/", 1)[0]
    red = [
        int(i["number"])
        for i in _gh(f"repos/{repo}/issues?state=open&labels=alert:red-light&per_page=10")
        if "pull_request" not in i
    ]
    permission = any(
        owner_permitted(_gh(f"repos/{repo}/issues/{n}/comments?per_page=100"), owner) for n in red
    )
    pr = _gh(f"repos/{repo}/pulls/{number}")
    sha = str(pr["head"]["sha"])
    runs = _gh(f"repos/{repo}/actions/runs?head_sha={sha}&per_page=100")["workflow_runs"]
    checks = _gh(f"repos/{repo}/commits/{sha}/check-runs?per_page=100")["check_runs"]
    files: list[str] = []
    for page in range(1, 31):  # GitHub PR fayllari ro'yxatini 3000 ta bilan cheklaydi
        batch = _gh(f"repos/{repo}/pulls/{number}/files?per_page=100&page={page}")
        files += [str(f[k]) for f in batch for k in ("filename", "previous_filename") if f.get(k)]
        if len(batch) < 100:
            break
    decision = decide(pr, runs, checks, files=files, red_issues=red, owner_permission=permission)
    return {"pr": number, "sha": sha, **asdict(decision)}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", required=True, help="OWNER/REPO")
    parser.add_argument("prs", nargs="*", type=int)
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", args.repo):
        parser.error("--repo: OWNER/REPO")
    for number in args.prs:
        print(json.dumps(evaluate(args.repo, number), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
