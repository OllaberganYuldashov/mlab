"""#558 (ARX-09): hujjatlardagi Django ilovalari ro'yxati `backend/apps/` bilan bir xil.

Avval CLAUDE.md §3 va ARCHITECTURE.md da mavjud bo'lmagan `integrity` ilovasi turardi — yangi
sessiya uni qidirib vaqt yo'qotardi.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APPS = {p.name for p in (ROOT / "backend" / "apps").iterdir() if (p / "apps.py").exists()}


def test_arx_09_claude_md_lists_real_apps() -> None:
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    block = text.split("Django ilovalari (`backend/apps/`):", 1)[1].split("Yangi ilova", 1)[0]
    listed = set(re.findall(r"`([a-z_]+)`", block.split("(", 1)[0]))
    assert listed == APPS


def test_arx_09_architecture_components_are_real_apps() -> None:
    text = (ROOT / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
    table = text.split("## Komponentlar", 1)[1].split("###", 1)[0]
    rows = set(re.findall(r"^\| `([a-z_]+)` \|", table, re.MULTILINE))
    assert rows == APPS
