"""Backend testlari uchun umumiy fixture'lar (NFR-08, NFR-14)."""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from django.utils import timezone
from drf_spectacular.generators import SchemaGenerator

from apps.courses.models import Topic
from apps.grading.content import import_labs
from apps.grading.models import Assignment
from apps.sections.models import AccessWindow, Membership, MembershipStatus, WindowMode
from tests.accounts.factories import make_user
from tests.sections.factories import decide_membership, make_membership, make_section

_LAB_ASSIGNMENT = """code: A01
title: Pandas bilan tozalash
topic: M02
statement: |
  `{dataset}` datasetidagi `{column}` ustunini tozalang.
steps:
  - key: load
    title: Yuklash
    points: 40
  - key: clean
    title: Tozalash
    points: 60
challenge: Outlier'larni IQR bilan toping.
independent: Boshqa datasetda takrorlang.
"""

_UNDERSTANDING_QUESTIONS = """questions:
  - text: "`clean` nimani saqlaydi?"
    options: ["Chegaradagi qatorlar", "Barcha qatorlar", "Faqat NaN"]
    answer: 0
  - text: "`removed` qanday hisoblanadi?"
    options: ["len(clean)", "len(df) - len(clean)"]
    answer: 1
  - text: "Indeks nega qayta tiklanadi?"
    options: ["0 dan ketma-ket bo'lishi uchun", "Tezlik uchun"]
    answer: 0
"""


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _approved_membership() -> Membership:
    member = decide_membership(make_membership(section=make_section(), student=make_user()))
    topic, _ = Topic.objects.get_or_create(
        course=member.section.course, code="M01", defaults={"title": "T", "order": 1}
    )
    AccessWindow.objects.create(
        section=member.section,
        topic=topic,
        mode=WindowMode.OPEN_NOW,
        opens_at=timezone.now() - timedelta(minutes=1),
    )
    return member


@pytest.fixture
def approve_membership() -> Callable[[Membership], Membership]:
    """A'zolikni bitta vaqt manbai bilan tasdiqlaydi (Docker/Windows soat siljishiga chidamli)."""
    return lambda m: decide_membership(m, MembershipStatus.APPROVED)


@pytest.fixture
def public_only_content(settings: Any) -> None:
    """Repodagi haqiqiy `content/` ni o'qiydigan testlar uchun (ADR-0014): yopiq kontent bo'lmasa
    ham ishlaydi. To'liq kontent testlari — MLab-content-private CI'sida."""
    settings.MLAB_CONTENT_PUBLIC_ONLY = True


@pytest.fixture
def content(tmp_path: Path) -> Path:
    """Minimal laboratoriya kontenti (`labs/A01-pandas`: 15 variant, ko'rinadigan/yashirin test)."""
    root = tmp_path / "content"
    lab = "labs/A01-pandas"
    _write(root, f"{lab}/assignment.yaml", _LAB_ASSIGNMENT)
    for level in ("basic", "medium", "advanced"):
        for n in range(1, 6):
            _write(
                root,
                f"{lab}/variants/{level}-{n}.yaml",
                f"params:\n  dataset: iris\n  column: c{n}\n",
            )
    _write(
        root,
        f"{lab}/tests/visible/load.py",
        "def test_loaded(ns, params):\n    assert 'df' in ns\n",
    )
    _write(
        root,
        f"{lab}/tests/hidden/load.py",
        "def test_shape(ns, params):\n    assert ns['df'].shape[0] > 0\n",
    )
    _write(
        root,
        f"{lab}/tests/hidden/clean.py",
        "def test_no_nan(ns, params):\n    assert not ns['df'].isna().any().any()\n",
    )
    _write(root, f"{lab}/solutions/basic.py", "import mlab\ndf = mlab.load('iris')\n")
    return root


@pytest.fixture
def membership(content: Path) -> Membership:
    """M01 laboratoriyasi import qilingan, kirish oynasi ochiq tasdiqlangan talaba."""
    member = _approved_membership()
    Topic.objects.create(course=member.section.course, code="M02", title="T2", order=2)
    import_labs(content, member.section.course)
    Assignment.objects.update(topic_code="M01")
    return member


@pytest.fixture
def membership_with_questions(content: Path) -> Membership:
    """M01 laboratoriyasi va tushunish savollari (INT-02) bilan tasdiqlangan talaba."""
    for file in (content / "labs/A01-pandas/variants").glob("*.yaml"):
        file.write_text(
            file.read_text(encoding="utf-8") + _UNDERSTANDING_QUESTIONS, encoding="utf-8"
        )
    member = _approved_membership()
    Topic.objects.create(course=member.section.course, code="M02", title="T2", order=2)
    import_labs(content, member.section.course)
    Assignment.objects.update(topic_code="M01")
    return member


@pytest.fixture(scope="session")
def openapi() -> dict[str, Any]:
    """DRF OpenAPI 3.0 sxemasi — sessiya davomida bir marta yaratiladi (NFR-08)."""
    generator = SchemaGenerator()  # type: ignore[no-untyped-call]
    schema = generator.get_schema(request=None, public=True)  # type: ignore[no-untyped-call]
    return dict(json.loads(json.dumps(schema, default=str)))
