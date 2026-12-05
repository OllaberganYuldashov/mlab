"""CNT-03, CNT-02 (#360): har bir ma'ruzada (M01-M22) mos vizual qadam va tezkor savol bor."""

from __future__ import annotations

import json
import re
from pathlib import Path

from apps.courses.content import load_course

CONTENT_DIR = Path(__file__).resolve().parents[3] / "content"
VISUAL_RE = re.compile(r"```visual\n(.*?)\n```", re.DOTALL)

EXPECTED_WIDGETS = {
    "M04": {"line-fit", "gradient-descent"},
    "M05": {"poly-fit"},
    "M07": {"decision-boundary"},
    "M08": {"knn"},
    "M09": {"tree-depth"},
    "M12": {"kmeans-steps"},
    "M14": {"pca-project"},
    "M16": {"neuron"},
    "M17": {"gradient-descent"},
}


def test_cnt_03_all_topics_have_visual_step_with_guidance_and_quiz() -> None:
    course = load_course(CONTENT_DIR)
    assert len(course.topics) == 22

    by_code = {t.code: t for t in course.topics}
    for topic in course.topics:
        assert 5 <= len(topic.steps) <= 10, f"{topic.code}: qadamlar soni {len(topic.steps)}"
        visual_steps = [s for s in topic.steps if "```visual" in s.body]
        assert visual_steps, f"{topic.code}: vizual qadam yo'q"
        for step in visual_steps:
            before = step.body.split("```visual", 1)[0].strip()
            assert "e'tibor bering" in before.lower(), (
                f"{topic.code} '{step.title}': vidjet oldidan 'nimaga e'tibor bering' yo'q"
            )
            assert step.question is not None, (
                f"{topic.code} '{step.title}': vizual qadamdan keyin tezkor savol yo'q"
            )

    for code, expected in EXPECTED_WIDGETS.items():
        found: set[str] = set()
        for step in by_code[code].steps:
            for match in VISUAL_RE.finditer(step.body):
                found.add(json.loads(match.group(1))["widget"])
        assert expected <= found, f"{code}: kutilgan {expected}, topilgan {found}"
