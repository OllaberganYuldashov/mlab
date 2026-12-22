"""AGR-05, AGR-07 (ADR-0014): yopiq kontentsiz (public-only) o'qish rejimi — faqat CI va lokal.

Yopiq fayllar yo'q bo'lsa ham public repo import bo'ladi; bor fayllar odatdagidek tekshiriladi.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

import pytest

from apps.courses.content import ContentError
from apps.grading.content import import_labs, load_labs
from apps.grading.models import Level, TestFile, TestKind, Variant
from apps.grading.solutions import check_labs
from tests.grading.test_agr_07_assignment_import import content  # noqa: F401  (fixture)
from tests.sections.factories import make_course

CONTENT = Path(__file__).resolve().parents[3] / "content"
LAB = "labs/A01-pandas"
PRIVATE_RE = re.compile(
    r"^labs/[^/]+/(independent/)?(tests/hidden|solutions)(/|$)|^labs/[^/]+/variants(/|$)"
    r"|(^|/)quiz\.aiken$"
)
QUESTIONS = """questions:
  - {text: "Birinchi savol?", options: ["ha", "yo'q"]}
  - {text: "Ikkinchi savol?", options: ["ha", "yo'q"], answer: 1}
"""


def _strip_private(root: Path) -> None:
    for path in sorted(root.rglob("*"), reverse=True):
        if PRIVATE_RE.search(path.relative_to(root).as_posix()):
            shutil.rmtree(path) if path.is_dir() else path.unlink()


@pytest.fixture
def public_repo_content(tmp_path: Path) -> Path:
    """Repodagi `content/` ning yopiq fayllarsiz nusxasi (yopiq fayllar hali bor yoki yo'qligidan
    qat'i nazar bir xil)."""
    root = tmp_path / "repo-content"
    shutil.copytree(CONTENT, root)
    _strip_private(root)
    return root


def test_agr_05_strict_mode_is_default(content: Path) -> None:  # noqa: F811
    _strip_private(content)
    with pytest.raises(ContentError, match="yashirin test yo'q"):
        load_labs(content)


def test_agr_05_public_only_allows_missing_private_files(content: Path) -> None:  # noqa: F811
    _strip_private(content)
    (lab,) = load_labs(content, public_only=True)
    assert [step.hidden for step in lab.steps] == [None, None]
    assert lab.steps[0].visible is not None
    filler = {"dataset": "dataset", "column": "column"}
    assert lab.variants == tuple(sorted((level, 1, filler) for level in Level.values))
    assert lab.questions == {}


@pytest.mark.usefixtures("public_only_content")
def test_agr_05_public_only_setting_is_used(content: Path) -> None:  # noqa: F811
    _strip_private(content)
    assert len(load_labs(content)) == 1


@pytest.mark.usefixtures("public_only_content")
def test_agr_05_public_only_answer_filler_only_when_missing(content: Path) -> None:  # noqa: F811
    variant = content / LAB / "variants" / "basic-1.yaml"
    variant.write_text(variant.read_text("utf-8") + QUESTIONS, "utf-8")
    (lab,) = load_labs(content)
    assert [q["answer"] for q in lab.questions[("basic", 1)]] == [0, 1]
    with pytest.raises(ContentError, match="text, options, answer"):
        load_labs(content, public_only=False)


@pytest.mark.parametrize(
    ("rel", "text", "message"),
    [
        ("tests/hidden/clean.py", "def test_x(:\n", "sintaksis"),
        ("tests/hidden/extra.py", "def test_x(ns, params):\n    pass\n", "qadam"),
        ("variants/basic-1.yaml", "params: {dataset: iris}\n", "column"),
    ],
)
def test_agr_05_public_only_still_validates_present_files(
    content: Path,  # noqa: F811
    rel: str,
    text: str,
    message: str,
) -> None:
    (content / LAB / rel).write_text(text, "utf-8")
    with pytest.raises(ContentError, match=message):
        load_labs(content, public_only=True)


def test_agr_05_public_only_rejects_partial_variant_set(content: Path) -> None:  # noqa: F811
    """Qisman variantlar — "yopiq repo yo'q" emas, kontent xatosi."""
    (content / LAB / "variants" / "basic-5.yaml").unlink()
    with pytest.raises(ContentError, match="kamida 5 variant"):
        load_labs(content, public_only=True)


@pytest.mark.usefixtures("public_only_content")
def test_agr_07_solution_check_ignores_public_only(content: Path) -> None:  # noqa: F811
    _strip_private(content)
    with pytest.raises(ContentError, match="yashirin test yo'q"):
        check_labs(content, lambda _payload: {})


@pytest.mark.django_db
def test_agr_05_full_content_replaces_fillers(
    content: Path,  # noqa: F811
    tmp_path: Path,
    settings: Any,
) -> None:
    """Lokal bazaga avval public-only, keyin overlay bilan import: to'ldiruvchilar almashadi."""
    course = make_course()
    public = tmp_path / "public"
    shutil.copytree(content, public)
    _strip_private(public)
    settings.MLAB_CONTENT_PUBLIC_ONLY = True
    import_labs(public, course)
    assert Variant.objects.count() == 3
    assert not TestFile.objects.filter(kind=TestKind.HIDDEN).exists()

    settings.MLAB_CONTENT_PUBLIC_ONLY = False
    import_labs(content, course)
    assert Variant.objects.count() == 15
    assert not Variant.objects.filter(params__dataset="dataset").exists()
    assert TestFile.objects.filter(kind=TestKind.HIDDEN).count() == 2


def test_agr_07_repo_labs_public_part_is_complete(public_repo_content: Path) -> None:
    labs = load_labs(public_repo_content, public_only=True)
    assert [lab.code for lab in labs] == [f"A{n:02d}" for n in range(1, 16)]
    topics = {
        p.name.split("-")[0] for p in (public_repo_content / "topics").iterdir() if p.is_dir()
    }
    for lab in labs:
        assert lab.topic in topics, lab.code
        assert lab.challenge, lab.code
        assert lab.independent.strip(), lab.code
        assert any(step.visible for step in lab.steps), lab.code
        assert lab.independent_steps, lab.code
        assert all(step.visible for step in lab.independent_steps), lab.code
        assert all(s.hidden is None for s in (*lab.steps, *lab.independent_steps)), lab.code
