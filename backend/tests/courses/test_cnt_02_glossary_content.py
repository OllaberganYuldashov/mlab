"""CNT-02 (#364): glossariy kontenti (~80 asosiy atama) va M01-M22 ma'ruzalardagi havolalar."""

from __future__ import annotations

import re
from pathlib import Path

from apps.courses.content import load_course

CONTENT_ROOT = Path(__file__).resolve().parents[3] / "content"

_FENCE_RE = re.compile(r"^(```|~~~)")
_HEADING_RE = re.compile(r"^#{1,6}\s+")
_INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
_BOLD_RE = re.compile(r"\*\*[^*\n]+\*\*")
_ITALIC_RE = re.compile(r"(?<!\*)\*[^*\n]+\*(?!\*)")
_GLOSSARY_REF_RE = re.compile(r"\[\[([^\]\n]+)\]\]")

_ORIGINAL_SLUGS = frozenset(
    {
        "accuracy",
        "clustering",
        "cross-validation",
        "epoch",
        "feature",
        "gradient-descent",
        "hyperparameter",
        "label",
        "normalization",
        "overfitting",
        "precision",
        "recall",
        "regularization",
        "underfitting",
    }
)

# Yangi M06 ma'ruzasida Random Search tilga olinmaydi, atama glossariyda qoladi (2026-12-22).
_UNLINKED_SLUGS = {"random-search"}


def _extract_step_refs(body: str) -> list[str]:
    """Kod bloki va inline koddan tashqaridagi [[...]] havolalarini qaytaradi."""
    refs: list[str] = []
    in_fence = False
    for line in body.splitlines():
        if _FENCE_RE.match(line.lstrip()):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        masked = _INLINE_CODE_RE.sub("", line)
        for match in _GLOSSARY_REF_RE.finditer(masked):
            refs.append(match.group(1))
    return refs


def _ref_target(raw: str) -> str:
    return raw.split("|", 1)[1].strip() if "|" in raw else raw.strip()


def test_cnt_02_glossary_has_around_80_complete_terms() -> None:
    course = load_course(CONTENT_ROOT)
    assert len(course.glossary) >= 75

    slugs = [item.slug for item in course.glossary]
    assert slugs == sorted(slugs), "glossary.yaml slug bo'yicha alifbo tartibida bo'lishi kerak"
    assert _ORIGINAL_SLUGS.issubset(set(slugs))

    topic_codes = {t.code for t in course.topics}
    covered_topics: set[str] = set()
    for item in course.glossary:
        assert len(item.definition) >= 25, f"{item.slug}: ta'rif juda qisqa"
        assert len(item.example) >= 10, f"{item.slug}: misol yetishmaydi"
        assert item.topics, f"{item.slug}: bog'liq mavzular (topics) bo'sh"
        assert set(item.topics).issubset(topic_codes)
        covered_topics.update(item.topics)

    assert covered_topics == topic_codes, (
        f"Glossariyda qamrab olinmagan mavzular: {sorted(topic_codes - covered_topics)}"
    )


def test_cnt_02_all_22_lectures_have_valid_first_occurrence_glossary_links() -> None:
    course = load_course(CONTENT_ROOT)
    assert len(course.topics) == 22

    by_key: dict[str, str] = {}
    for item in course.glossary:
        by_key[item.slug.casefold()] = item.slug
        by_key[item.term.strip().casefold()] = item.slug

    all_used_slugs: set[str] = set()
    for topic in course.topics:
        seen_slugs: set[str] = set()
        for step in topic.steps:
            assert not _GLOSSARY_REF_RE.search(step.title), (
                f"{topic.code}: qadam sarlavhasida [[...]] bo'lmasligi kerak ({step.title})"
            )
            in_fence = False
            for line in step.body.splitlines():
                if _FENCE_RE.match(line.lstrip()):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                masked = _INLINE_CODE_RE.sub("", line)
                if _HEADING_RE.match(line):
                    assert not _GLOSSARY_REF_RE.search(masked), (
                        f"{topic.code}: sarlavhada [[...]] bo'lmasligi kerak: {line}"
                    )
                for bold in _BOLD_RE.finditer(masked):
                    assert not _GLOSSARY_REF_RE.search(bold.group(0)), (
                        f"{topic.code}: **...** ichida [[...]] ishlamaydi: {bold.group(0)}"
                    )
                for italic in _ITALIC_RE.finditer(masked):
                    assert not _GLOSSARY_REF_RE.search(italic.group(0)), (
                        f"{topic.code}: *...* ichida [[...]] ishlamaydi: {italic.group(0)}"
                    )
            for raw in _extract_step_refs(step.body):
                target = _ref_target(raw).casefold()
                assert target in by_key, f"{topic.code}: noma'lum glossariy havolasi '{raw}'"
                slug = by_key[target]
                assert slug not in seen_slugs, (
                    f"{topic.code}: '{slug}' ma'ruzada faqat birinchi uchrashda havola qilinsin"
                )
                seen_slugs.add(slug)

        assert len(seen_slugs) >= 3, (
            f"{topic.code}: kamida 3 ta glossariy havolasi bo'lishi kerak (hozir {len(seen_slugs)})"
        )
        all_used_slugs.update(seen_slugs)

    unlinked = {item.slug for item in course.glossary} - all_used_slugs
    assert unlinked == _UNLINKED_SLUGS, (
        f"Birorta ham ma'ruzada havola qilinmagan atamalar: {sorted(unlinked)}"
    )
