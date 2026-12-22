"""AGR-05 (ADR-0014): yopiq kontent overlay'i va public repo qo'riqchisi — haqiqiy bash, git.

`scripts/content-private.sh` yopiq repodan `content/` ga nusxalaydi,
`scripts/check-public-content.sh` esa yopiq fayl git'da kuzatilsa xato beradi. Skript chiqishida
fayl matni bo'lmasligi kerak: public CI logi hammaga ochiq.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / "scripts" / "content-private.sh"
GUARD = ROOT / "scripts" / "check-public-content.sh"
SECRET = "SIR-MATN-LOGGA-CHIQMASIN"

PRIVATE = {
    "labs/A01-x/tests/hidden/load.py": f"# {SECRET}\n",
    "labs/A01-x/independent/tests/hidden/fill.py": f"# {SECRET}\n",
    "labs/A01-x/solutions/solution.py": f"# {SECRET}\n",
    "labs/A01-x/independent/solutions/wrong.py": f"# {SECRET}\n",
    "labs/A01-x/variants/basic-1.yaml": f"params: {{}}\nquestions: [{{text: {SECRET}, answer: 0}}]",
    "topics/M01-x/quiz.aiken": f"{SECRET}\nA) x\nB) y\nANSWER: A\n",
}
# Bo'lsa nusxalanadi, yo'qligi xato emas (AI-10): ustoz eslatmalari.
OPTIONAL = {
    "labs/A01-x/tutor.yaml": f"steps: {{load: {{goal: {SECRET}}}}}\n",
    "labs/A01-x/independent/tutor.yaml": f"steps: {{fill: {{goal: {SECRET}}}}}\n",
}
PUBLIC = {
    "course.yaml": "slug: ml\n",
    "labs/A01-x/assignment.yaml": "code: A01\n",
    "labs/A01-x/tests/visible/load.py": "def test_x(ns, params): ...\n",
    "topics/M01-x/lecture.md": "```quiz\nquestion: Savol?\nanswer: A\n```\n",
    "README.md": "Aiken: `ANSWER: <harf>` qatori.\n",
}


def _write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _tree(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): p.read_text(encoding="utf-8")
        for p in root.rglob("*")
        if p.is_file()
    }


def _run(script: Path, *args: Path | str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["bash", str(script), *map(str, args)],  # noqa: S607
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert SECRET not in result.stdout + result.stderr
    return result


@pytest.fixture
def private(tmp_path: Path) -> Path:
    root = tmp_path / "private"
    _write(root, PRIVATE)
    _write(root, {"README.md": "x\n", "drafts/topics/M01-x/quiz.aiken": "x\n", "docs/a.md": "x\n"})
    return root


@pytest.fixture
def public(tmp_path: Path) -> Path:
    root = tmp_path / "content"
    _write(root, PUBLIC)
    return root


def test_agr_05_overlay_copies_only_private_paths(private: Path, public: Path) -> None:
    result = _run(OVERLAY, private, public)
    assert result.returncode == 0, result.stderr
    assert _tree(public) == {**PUBLIC, **PRIVATE}


def test_agr_05_overlay_is_idempotent_and_removes_stale_files(private: Path, public: Path) -> None:
    _write(
        public,
        {
            "labs/A01-x/tests/hidden/old.py": "eski\n",
            "labs/A02-y/variants/basic-1.yaml": "eski\n",
            "topics/M02-y/quiz.aiken": "eski\n",
        },
    )
    for _ in range(2):
        result = _run(OVERLAY, private, public)
        assert result.returncode == 0, result.stderr
        assert _tree(public) == {**PUBLIC, **PRIVATE}
    assert not (public / "labs" / "A02-y").exists()


def test_ai_10_overlay_copies_tutor_notes_and_removes_stale_ones(
    private: Path, public: Path
) -> None:
    _write(private, OPTIONAL)
    assert _run(OVERLAY, private, public).returncode == 0
    assert _tree(public) == {**PUBLIC, **PRIVATE, **OPTIONAL}
    for rel in OPTIONAL:
        (private / rel).unlink()
    assert _run(OVERLAY, private, public).returncode == 0
    assert _tree(public) == {**PUBLIC, **PRIVATE}


def test_agr_05_overlay_missing_private_repo_leaves_content(tmp_path: Path, public: Path) -> None:
    _write(public, PRIVATE)
    result = _run(OVERLAY, tmp_path / "yoq", public)
    assert result.returncode == 1
    assert "yopiq repo papkasi topilmadi" in result.stderr
    assert _tree(public) == {**PUBLIC, **PRIVATE}


@pytest.mark.parametrize("missing", sorted(PRIVATE))
def test_agr_05_overlay_rejects_incomplete_private_repo(
    private: Path, public: Path, missing: str
) -> None:
    """To'liq bo'lmagan klon bilan eski kontent o'chib ketmasin."""
    _write(public, PRIVATE)
    (private / missing).unlink()
    result = _run(OVERLAY, private, public)
    assert result.returncode == 1
    assert "to'liq emas" in result.stderr
    assert _tree(public) == {**PUBLIC, **PRIVATE}


def test_agr_05_overlay_rejects_unexpected_files_and_symlinks(private: Path, public: Path) -> None:
    extra = private / "labs/A01-x/assignment.yaml"
    extra.write_text("code: A99\n", encoding="utf-8")
    result = _run(OVERLAY, private, public)
    assert result.returncode == 1
    assert "labs/A01-x/assignment.yaml" in result.stderr
    extra.unlink()

    (private / "labs/A01-x/solutions/link.py").symlink_to("/etc/hostname")
    result = _run(OVERLAY, private, public)
    assert result.returncode == 1
    assert "symlink" in result.stderr
    assert _tree(public) == PUBLIC


def test_agr_05_overlay_rejects_wrong_target(private: Path, tmp_path: Path) -> None:
    target = tmp_path / "boshqa"
    target.mkdir()
    result = _run(OVERLAY, private, target)
    assert result.returncode == 1
    assert "course.yaml" in result.stderr


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    _write(root / "content", PUBLIC)
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    return root


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)  # noqa: S607


def test_agr_05_guard_passes_public_content(repo: Path) -> None:
    result = _run(GUARD, repo)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("rel", sorted(PRIVATE | OPTIONAL))
def test_agr_05_guard_fails_on_each_private_path(repo: Path, rel: str) -> None:
    _write(repo / "content", {rel: (PRIVATE | OPTIONAL)[rel]})
    _git(repo, "add", "-A")
    result = _run(GUARD, repo)
    assert result.returncode == 1
    assert f"content/{rel}" in result.stderr


@pytest.mark.parametrize(
    ("rel", "text", "message"),
    [
        ("docs/duet/quiz.aiken", "x\n", "yopiq yo'ldagi fayl"),
        ("content/topics/M01-x/savollar.txt", "Savol\nA) x\nB) y\nANSWER: B\n", "ANSWER:"),
        ("content/labs/A01-x/variants-old.yaml", 'q: [{"text": "x", "answer": 1}]\n', "answer"),
        ("content/labs/A01-x/variants/basic-1.yml", "params: {}\n", "yopiq yo'ldagi fayl"),
    ],
)
def test_agr_05_guard_fails_on_moved_or_renamed_content(
    repo: Path, rel: str, text: str, message: str
) -> None:
    _write(repo, {rel: text})
    _git(repo, "add", "-A")
    result = _run(GUARD, repo)
    assert result.returncode == 1
    assert message in result.stderr
    assert rel in result.stderr


def test_agr_05_guard_ignores_untracked_overlay(repo: Path) -> None:
    """Lokal overlay (.gitignore ostida) xato emas — faqat kuzatiladigan fayllar tekshiriladi."""
    _write(repo / "content", PRIVATE)
    assert _run(GUARD, repo).returncode == 0


def test_agr_05_guard_fails_outside_git(tmp_path: Path) -> None:
    assert _run(GUARD, tmp_path).returncode == 1
