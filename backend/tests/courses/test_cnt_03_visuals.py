"""CNT-03 (#358): yangi vizual vidjetlar (1) import validatsiyasi."""

from __future__ import annotations

from pathlib import Path

import pytest

from apps.courses.content import VISUAL_WIDGETS, ContentError, load_course


def _write_lecture(root: Path, visual_yaml: str) -> Path:
    (root / "course.yaml").write_text("slug: ml\ntitle: ML\nversion: '1'\n", encoding="utf-8")
    topic = root / "topics" / "M04-regressiya"
    topic.mkdir(parents=True)
    (topic / "meta.yaml").write_text(
        "code: M04\ntitle: Regressiya\norder: 1\n", encoding="utf-8"
    )
    (topic / "lecture.md").write_text(
        f"# Regressiya\n\n## Vizual qadam\n\n```visual\n{visual_yaml}\n```\n",
        encoding="utf-8",
    )
    return root


def test_visual_widgets_registry_contains_new_widgets() -> None:
    for name in ("gradient-descent", "poly-fit", "decision-boundary"):
        assert name in VISUAL_WIDGETS


@pytest.mark.parametrize(
    ("yaml_body", "expected"),
    [
        (
            "widget: gradient-descent\ntitle: Gradient\nstart_x: -2.5\nlr: 0.3\nsteps: 10",
            {
                "widget": "gradient-descent",
                "title": "Gradient",
                "start_x": -2.5,
                "lr": 0.3,
                "steps": 10,
            },
        ),
        (
            "widget: poly-fit\ntitle: Polinom\nseed: 7\nmax_degree: 8",
            {"widget": "poly-fit", "title": "Polinom", "seed": 7, "max_degree": 8},
        ),
        (
            "widget: decision-boundary\ntitle: Chegara\nseed: 12",
            {"widget": "decision-boundary", "title": "Chegara", "seed": 12},
        ),
    ],
)
def test_new_visual_widgets_valid_specs(
    tmp_path: Path, yaml_body: str, expected: dict[str, object]
) -> None:
    course = load_course(_write_lecture(tmp_path, yaml_body))
    body = course.topics[0].steps[0].body
    assert "```visual" in body
    for key in expected:
        assert f'"{key}"' in body


@pytest.mark.parametrize(
    "bad_yaml",
    [
        "widget: gradient-descent\nlr: 5.0",
        "widget: gradient-descent\nstart_x: true",
        "widget: gradient-descent\nsteps: 0",
        "widget: gradient-descent\nseed: 1",
        "widget: poly-fit\nmax_degree: 15",
        "widget: poly-fit\nmax_degree: 1",
        "widget: poly-fit\nlr: 0.1",
        "widget: decision-boundary\nseed: -1",
        "widget: decision-boundary\npoints: [[0, 1], [1, 2]]",
    ],
)
def test_new_visual_widgets_reject_invalid_params(tmp_path: Path, bad_yaml: str) -> None:
    with pytest.raises(ContentError):
        load_course(_write_lecture(tmp_path, bad_yaml))
