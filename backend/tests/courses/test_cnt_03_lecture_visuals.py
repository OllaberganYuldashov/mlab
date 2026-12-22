"""CNT-03, CNT-02 (#360): ma'ruzalarda mos vizual qadam va tezkor savol bor (istisnolar bor)."""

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

# Duet ma'ruzalari (2026-12-22): mos vidjet yo'q mavzuga vidjet qo'yilmaydi
# (docs/duet/materiallar/STANDART-va-PROMPT.md, 2-bo'lim). Vidjet qo'shilsa, ro'yxatdan olinadi.
NO_WIDGET_TOPICS = {"M03", "M06", "M10", "M13", "M18", "M20", "M22"}
# Vizual qadamida tezkor savol yo'q (savollar boshqa qadamlarda).
NO_VISUAL_QUIZ_TOPICS = {"M21"}


def test_cnt_03_all_topics_have_visual_step_with_guidance_and_quiz() -> None:
    course = load_course(CONTENT_DIR)
    assert len(course.topics) == 22

    by_code = {t.code: t for t in course.topics}
    for topic in course.topics:
        assert 5 <= len(topic.steps) <= 10, f"{topic.code}: qadamlar soni {len(topic.steps)}"
        visual_steps = [s for s in topic.steps if "```visual" in s.body]
        assert bool(visual_steps) == (topic.code not in NO_WIDGET_TOPICS), (
            f"{topic.code}: vizual qadam NO_WIDGET_TOPICS ro'yxatiga mos emas"
        )
        assert any(s.question is not None for s in topic.steps), f"{topic.code}: tezkor savol yo'q"
        for step in visual_steps:
            before = step.body.split("```visual", 1)[0].strip()
            assert "e'tibor bering" in before.lower(), (
                f"{topic.code} '{step.title}': vidjet oldidan 'nimaga e'tibor bering' yo'q"
            )
            assert (step.question is not None) == (topic.code not in NO_VISUAL_QUIZ_TOPICS), (
                f"{topic.code} '{step.title}': tezkor savol NO_VISUAL_QUIZ_TOPICS ga mos emas"
            )

    for code, expected in EXPECTED_WIDGETS.items():
        found: set[str] = set()
        for step in by_code[code].steps:
            for match in VISUAL_RE.finditer(step.body):
                found.add(json.loads(match.group(1))["widget"])
        assert expected <= found, f"{code}: kutilgan {expected}, topilgan {found}"
