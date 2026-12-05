"""CNT-03 (#359): yangi vizual vidjetlar (2) import validatsiyasi."""

from __future__ import annotations

from pathlib import Path

import pytest

from apps.courses.content import VISUAL_WIDGETS, ContentError, load_course


def _write_lecture(root: Path, visual_yaml: str) -> Path:
    (root / "course.yaml").write_text("slug: ml\ntitle: ML\nversion: '1'\n", encoding="utf-8")
    topic = root / "topics" / "M12-klasterlash"
    topic.mkdir(parents=True)
    (topic / "meta.yaml").write_text(
        "code: M12\ntitle: Klasterlash\norder: 1\n", encoding="utf-8"
    )
    (topic / "lecture.md").write_text(
        f"# Klasterlash\n\n## Vizual qadam\n\n```visual\n{visual_yaml}\n```\n",
        encoding="utf-8",
    )
    return root


def test_visual_widgets_2_in_registry() -> None:
    for name in ("kmeans-steps", "pca-project", "tree-depth", "neuron"):
        assert name in VISUAL_WIDGETS


@pytest.mark.parametrize(
    ("yaml_body", "expected_keys"),
    [
        ("widget: kmeans-steps\ntitle: k-means\nseed: 5\nk_max: 5", ("widget", "seed", "k_max")),
        ("widget: pca-project\ntitle: PCA\nseed: 11", ("widget", "seed")),
        ("widget: tree-depth\ntitle: Daraxt\nseed: 42\nmax_depth: 5", ("widget", "max_depth")),
        ("widget: neuron\ntitle: Neyron", ("widget", "title")),
    ],
)
def test_visual_widgets_2_valid(
    tmp_path: Path, yaml_body: str, expected_keys: tuple[str, ...]
) -> None:
    course = load_course(_write_lecture(tmp_path, yaml_body))
    body = course.topics[0].steps[0].body
    assert "```visual" in body
    for key in expected_keys:
        assert f'"{key}"' in body


@pytest.mark.parametrize(
    "bad_yaml",
    [
        "widget: kmeans-steps\nk_max: 1",
        "widget: kmeans-steps\nk_max: 9",
        "widget: pca-project\nmax_depth: 3",
        "widget: tree-depth\nmax_depth: 0",
        "widget: tree-depth\nmax_depth: 10",
        "widget: neuron\nseed: 1",
    ],
)
def test_visual_widgets_2_reject_invalid(tmp_path: Path, bad_yaml: str) -> None:
    with pytest.raises(ContentError):
        load_course(_write_lecture(tmp_path, bad_yaml))
