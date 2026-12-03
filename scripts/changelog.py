"""`docs/CHANGELOG.md` ning [Unreleased] bo'limini merge bo'lgan PR sarlavhalaridan yig'adi (#276).

CHANGELOG qo'lda yozilmaydi: PR sarlavhalari Conventional Commits va talab ID bilan
(CLAUDE.md 2-bo'lim), shu skript ularni Keep a Changelog bo'limlariga ajratadi: feat → Added,
fix → Fixed, security yoki [SEC] → Security, qolgani (refactor, chore, ci, docs, ...) → Changed.
Har qator: sarlavha (tur prefiksisiz, talab ID bilan) va PR raqami.
Faqat stdlib + `gh api` (REST; GraphQL bulut sessiyasida bloklangan).

Ishga tushirish (haftalik review va iteratsiya yakunida):
    python3 scripts/changelog.py --since 2026-12-02 --write docs/CHANGELOG.md
`--since` — sana, ISO vaqt yoki git teg/commit (uning vaqti olinadi). `--write`siz — natija ekranga.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import UTC, datetime
from typing import Any

SECTIONS = ("Added", "Changed", "Fixed", "Security")
_TYPE = re.compile(r"^(?P<type>[a-z]+)(?:\([^)]*\))?!?:\s*(?P<desc>.+)$")
_REQ_ID = re.compile(r"\b[A-Z]{2,5}-\d{2,3}[a-z]?\b")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def _split(title: str) -> tuple[str, str]:
    m = _TYPE.match(title.strip())
    if not m:
        return "", title.strip()
    return m["type"], m["desc"].strip()


def classify(title: str) -> str:
    kind, _ = _split(title)
    if kind == "security" or "[SEC]" in title:
        return "Security"
    return {"feat": "Added", "fix": "Fixed"}.get(kind, "Changed")


def requirement_ids(title: str) -> list[str]:
    """Talab ID'lari (AUTH-02, NFR-13 ...); iteratsiya kodi (I4-12) va issue raqami kirmaydi."""
    return list(_REQ_ID.findall(title))


def line(pr: dict[str, Any]) -> str:
    _, desc = _split(pr["title"])
    desc = desc.replace("[SEC]", "").strip()
    return f"- {desc} — PR #{pr['number']}"


def render(prs: list[dict[str, Any]]) -> str:
    groups: dict[str, list[dict[str, Any]]] = {s: [] for s in SECTIONS}
    for pr in sorted(prs, key=lambda p: (p["merged_at"], p["number"])):
        groups[classify(pr["title"])].append(pr)
    blocks = [
        "\n".join([f"### {name}", *(line(p) for p in items)])
        for name, items in groups.items()
        if items
    ]
    return "\n\n".join(blocks)


def merged_since(prs: list[dict[str, Any]], since: str) -> list[dict[str, Any]]:
    return [
        p
        for p in prs
        if p.get("merged_at") and p["merged_at"] >= since and p.get("base", {}).get("ref") == "main"
    ]


def gh_json(path: str) -> list[dict[str, Any]]:
    out = subprocess.run(  # noqa: S603
        ["gh", "api", path],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    )
    data: list[dict[str, Any]] = json.loads(out.stdout)
    return data


def repo_slug() -> str:
    url = subprocess.run(
        ["git", "remote", "get-url", "origin"],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    m = re.search(r"github\.com[:/]+([^/]+/[^/.]+)", url) or re.search(r"/git/([^/]+/[^/.]+)", url)
    if not m:
        raise SystemExit(f"origin'dan repo aniqlanmadi: {url}")
    return m[1]


def fetch(repo: str, since: str, per_page: int = 100) -> list[dict[str, Any]]:
    """Yopilgan PR'lar `updated` bo'yicha kamayish tartibida; `since`dan eskisida to'xtaydi.

    `--paginate` ishlatilmaydi (ba'zan birinchi sahifadan keyin jim to'xtaydi) — sahifalar qo'lda.
    """
    result: list[dict[str, Any]] = []
    page = 1
    while True:
        items = gh_json(
            f"repos/{repo}/pulls?state=closed&base=main&sort=updated&direction=desc"
            f"&per_page={per_page}&page={page}"
        )
        result.extend(items)
        if len(items) < per_page or items[-1]["updated_at"] < since:
            break
        page += 1
    return merged_since(result, since)


def normalize_since(value: str) -> str:
    if _ISO.match(value):
        return value
    if _DATE.match(value):
        return f"{value}T00:00:00Z"
    iso = subprocess.run(  # noqa: S603
        ["git", "log", "-1", "--format=%cI", value],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return datetime.fromisoformat(iso).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def replace_unreleased(text: str, body: str) -> str:
    head = "## [Unreleased]\n"
    start = text.find(head)
    if start < 0:
        raise ValueError("CHANGELOG'da '## [Unreleased]' sarlavhasi yo'q")
    rest_at = text.find("\n## [", start + len(head))
    tail = text[rest_at + 1 :] if rest_at >= 0 else ""
    content = body.strip() or "_O'zgarish yo'q._"
    joined = text[: start + len(head)] + content + "\n"
    return joined + ("\n" + tail if tail else "")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--since", required=True, help="sana (YYYY-MM-DD), ISO vaqt yoki git teg")
    parser.add_argument("--repo", help="owner/name (default: origin)")
    parser.add_argument("--write", help="CHANGELOG fayli: [Unreleased] bo'limi almashtiriladi")
    args = parser.parse_args(argv)
    body = render(fetch(args.repo or repo_slug(), normalize_since(args.since)))
    if args.write:
        with open(args.write, encoding="utf-8") as f:
            text = f.read()
        with open(args.write, "w", encoding="utf-8") as f:
            f.write(replace_unreleased(text, body))
    else:
        print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
