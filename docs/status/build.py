"""docs/status/*.json ni live.json (GitHub) va plan.py (epiklar) dan yasaydi (#267).

Reja va holat qo'lda yozilmaydi: `python3 scripts/sync_status.py` GitHub Milestones va Issues'dan
`live.json` ni yangilaydi va shu skriptni chaqiradi. `plan.py` da faqat reliz/iteratsiya metadatasi
va hali issue ochilmagan epiklar (`EPICS`) qoladi (docs/status/README.md).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from plan import EPICS, ITERATIONS, META, RELEASES

HERE = Path(__file__).resolve().parent
POINTS = {"S": 1, "M": 2}
STATUSES = {"done", "in_progress", "ready", "planned", "blocked"}


def apply_live(
    epics: list[dict[str, Any]], meta: dict[str, Any], live: dict[str, Any]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """live.json dagi GitHub issue tasklarini `plan.EPICS` bilan birlashtiradi."""
    live_tasks = [dict(t) for t in live.get("tasks", [])]
    merged = live_tasks + [dict(e) for e in epics]
    out = {**meta, "as_of": live.get("as_of") or meta["as_of"]}
    if not out.get("next_task"):
        out["next_task"] = live.get("next_task", "")
    return merged, out


def compute_rows(
    tasks: list[dict[str, Any]], iterations: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Tasklarni tekshiradi va har biri uchun ball (`points`) hisoblaydi."""
    est = {i["iteration"]: i["est_points"] for i in iterations}
    iter_keys = set(est)
    rows: list[dict[str, Any]] = []
    epics: dict[str, list[dict[str, Any]]] = {}
    for t in tasks:
        if t["status"] not in STATUSES:
            raise ValueError(f"Noma'lum holat: {t}")
        if t["iteration"] not in iter_keys:
            raise ValueError(f"Noma'lum iteratsiya: {t}")
        row = {**t, "points": POINTS.get(t.get("size", ""), 0)}
        if str(t["key"]).startswith("E-"):
            epics.setdefault(t["iteration"], []).append(row)
        rows.append(row)
    # Epik (hali issue'larga bo'linmagan) — iteratsiya taxminini epiklarga teng bo'lib beradi.
    for iteration, items in epics.items():
        total, n = est[iteration] or 0, len(items)
        shares = [total // n + (1 if k < total % n else 0) for k in range(n)]
        for row, share in zip(items, shares, strict=True):
            row["points"] = share
    return rows


def main() -> None:
    live_path = HERE / "live.json"
    live = json.loads(live_path.read_text(encoding="utf-8")) if live_path.exists() else {}
    tasks, meta = apply_live(EPICS, META, live)
    rows = compute_rows(tasks, ITERATIONS)
    for name, data in (
        ("tasks", rows),
        ("iterations", ITERATIONS),
        ("releases", RELEASES),
        ("meta", [meta]),
    ):
        (HERE / f"{name}.json").write_text(
            json.dumps({"rows": data}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
    print(f"{len(rows)} task, {len(ITERATIONS)} iteratsiya, {len(RELEASES)} reliz")


if __name__ == "__main__":
    main()
