"""scripts/changelog.py: CHANGELOG merge bo'lgan PR sarlavhalaridan yig'iladi (#276).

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


def _load() -> ModuleType:
    path = ROOT / "scripts" / "changelog.py"
    spec = importlib.util.spec_from_file_location("changelog", path)
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["changelog"] = module
    spec.loader.exec_module(module)
    return module


cl = _load()


NOW = "2026-12-03T10:00:00Z"


def _pr(number: int, title: str, merged_at: str | None = NOW, base: str = "main") -> dict[str, Any]:
    return {
        "number": number,
        "title": title,
        "merged_at": merged_at,
        "base": {"ref": base},
        "updated_at": merged_at or NOW,
    }


@pytest.mark.parametrize(
    ("title", "section"),
    [
        ("feat: AI provider layer (AI-07, #228)", "Added"),
        ("feat(tutor)!: new modes (AI-01)", "Added"),
        ("fix: lockout counter (AUTH-02)", "Fixed"),
        ("security: hide hidden tests (AGR-03)", "Security"),
        ("fix: [SEC] escape chat html (COM-02)", "Security"),
        ("refactor: split views", "Changed"),
        ("chore: bump deps", "Changed"),
        ("ci: sandbox job (AGR-04)", "Changed"),
        ("docs: learn stlite", "Changed"),
        ("Update merge-if-green.sh", "Changed"),
    ],
)
def test_classify_maps_conventional_type_to_section(title: str, section: str) -> None:
    assert cl.classify(title) == section


def test_line_strips_type_prefix_keeps_ids_and_pr_number() -> None:
    line = cl.line(_pr(280, "ci: real sandbox chain job in CI (AGR-04, #214)"))
    assert line == "- real sandbox chain job in CI (AGR-04, #214) — PR #280"


def test_requirement_ids_found_in_title() -> None:
    assert cl.requirement_ids("feat: x (AI-07, NFR-13, I4-12, #228)") == ["AI-07", "NFR-13"]


def test_render_groups_sections_in_keep_a_changelog_order_and_skips_empty() -> None:
    prs = [
        _pr(3, "fix: b (AUTH-02)", "2026-12-03T12:00:00Z"),
        _pr(1, "feat: a (AI-07)", "2026-12-03T10:00:00Z"),
        _pr(2, "feat: c (AI-05)", "2026-12-03T11:00:00Z"),
    ]
    text = cl.render(prs)
    assert text.splitlines() == [
        "### Added",
        "- a (AI-07) — PR #1",
        "- c (AI-05) — PR #2",
        "",
        "### Fixed",
        "- b (AUTH-02) — PR #3",
    ]


def test_merged_since_filters_unmerged_other_base_and_old() -> None:
    prs = [
        _pr(1, "feat: new", "2026-12-03T10:00:00Z"),
        _pr(2, "feat: closed not merged", None),
        _pr(3, "feat: other base", "2026-12-03T10:00:00Z", base="dev"),
        _pr(4, "feat: old", "2026-12-01T10:00:00Z"),
    ]
    assert [p["number"] for p in cl.merged_since(prs, "2026-12-02T00:00:00Z")] == [1]


def test_replace_unreleased_keeps_header_and_released_versions() -> None:
    released = "## [0.1.0] - 2026-11-30\n- kept\n"
    old = f"# CHANGELOG\n\nintro\n\n## [Unreleased]\n### Added\n- manual\n\n{released}"
    new = cl.replace_unreleased(old, "### Fixed\n- x — PR #9")
    assert new == f"# CHANGELOG\n\nintro\n\n## [Unreleased]\n### Fixed\n- x — PR #9\n\n{released}"


def test_replace_unreleased_at_end_of_file() -> None:
    new = cl.replace_unreleased("# C\n\n## [Unreleased]\n- old\n", "")
    assert new == "# C\n\n## [Unreleased]\n_O'zgarish yo'q._\n"


def test_replace_unreleased_requires_heading() -> None:
    with pytest.raises(ValueError, match="Unreleased"):
        cl.replace_unreleased("# C\n", "x")


def test_fetch_pages_until_older_than_since(monkeypatch: pytest.MonkeyPatch) -> None:
    pages = {
        1: [_pr(5, "feat: new", "2026-12-03T10:00:00Z"), _pr(4, "fix: y", "2026-12-02T10:00:00Z")],
        2: [_pr(3, "feat: old", "2026-11-20T10:00:00Z")],
        3: [_pr(2, "feat: never fetched", "2026-11-19T10:00:00Z")],
    }
    calls: list[int] = []

    def fake_gh(path: str) -> list[dict[str, Any]]:
        page = int(path.rsplit("page=", 1)[1])
        calls.append(page)
        return pages.get(page, [])

    monkeypatch.setattr(cl, "gh_json", fake_gh)
    got = cl.fetch("o/r", "2026-12-01T00:00:00Z", per_page=2)
    assert [p["number"] for p in got] == [5, 4]
    assert calls == [1, 2]


def test_main_writes_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    target = tmp_path / "CHANGELOG.md"
    target.write_text("# C\n\n## [Unreleased]\n- old\n", encoding="utf-8")
    monkeypatch.setattr(cl, "fetch", lambda repo, since, per_page=100: [_pr(7, "feat: z (AI-07)")])
    assert cl.main(["--since", "2026-12-02", "--repo", "o/r", "--write", str(target)]) == 0
    expected = "# C\n\n## [Unreleased]\n### Added\n- z (AI-07) — PR #7\n"
    assert target.read_text(encoding="utf-8") == expected


def test_main_prints_without_write(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(cl, "fetch", lambda repo, since, per_page=100: [_pr(8, "fix: q")])
    assert cl.main(["--since", "2026-12-02T05:00:00Z", "--repo", "o/r"]) == 0
    assert capsys.readouterr().out == "### Fixed\n- q — PR #8\n"


def test_since_accepts_date_and_iso() -> None:
    assert cl.normalize_since("2026-12-02") == "2026-12-02T00:00:00Z"
    assert cl.normalize_since("2026-12-02T05:00:00Z") == "2026-12-02T05:00:00Z"
