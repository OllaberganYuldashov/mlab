"""CNT-02 (#357): glossariy formati (`glossary.yaml`), `[[atama]]` havolasi va API."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from django.core.cache import cache
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.courses.content import ContentError, apply, import_content, load_course
from apps.courses.models import Course, GlossaryTerm, Topic
from tests.accounts.factories import make_user
from tests.sections.factories import (
    decide_membership,
    make_course,
    make_instructor,
    make_membership,
    make_section,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache() -> Iterator[None]:
    cache.clear()
    yield
    cache.clear()


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _minimal_course(
    tmp_path: Path,
    *,
    lecture_body: str = "Bu [[overfitting]] va [[qayta o'qitish|Overfitting]], `[[yozma]]`.\n",
    glossary_yaml: str | None = None,
) -> Path:
    root = tmp_path / "content"
    _write(root, "course.yaml", "slug: ml-101\ntitle: ML asoslari\nversion: '1.0'\n")
    _write(root, "topics/M01-kirish/meta.yaml", "code: M01\ntitle: Kirish\norder: 1\n")
    _write(
        root,
        "topics/M01-kirish/lecture.md",
        f"# Kirish\n\n## Qadam\n\n{lecture_body}\n```python\nx = '[[yoq_atama]]'\n```\n",
    )
    if glossary_yaml is not None:
        _write(root, "glossary.yaml", glossary_yaml)
    return root


DEFAULT_GLOSSARY = """terms:
  - slug: overfitting
    term: Overfitting
    definition: Model o'qitish ma'lumotini yodlab olib, yangi ma'lumotda yomon ishlashi.
    example: 15-darajali polinom o'qitishda 100%, testda 45% berishi.
    topics:
      - M01
  - slug: bias
    term: Bias (siljish)
    definition: Soddalashtirilgan modelning tizimli xatosi.
"""


def _client(user: User | None) -> APIClient:
    client = APIClient()
    if user is not None:
        client.force_authenticate(user)
    return client


def _approved(course: Course) -> User:
    m = decide_membership(make_membership(section=make_section(course=course), student=make_user()))
    return m.student


def test_cnt_02_glossary_import_idempotent_and_sync(tmp_path: Path) -> None:
    root = _minimal_course(tmp_path, glossary_yaml=DEFAULT_GLOSSARY)
    first = import_content(root)
    assert first.created["glossary"] == 2
    terms = list(GlossaryTerm.objects.order_by("slug"))
    assert [t.slug for t in terms] == ["bias", "overfitting"]
    assert terms[1].topics == ["M01"]
    old_hash = Course.objects.get().content_hash

    assert not import_content(root).changed

    # O'chirish va yangilash sinxron bo'ladi, content_hash o'zgaradi
    _write(
        root,
        "glossary.yaml",
        """terms:
  - slug: overfitting
    term: Overfitting
    definition: Yangilangan ta'rif.
    topics: [M01]
""",
    )
    second = import_content(root)
    assert second.updated["glossary"] == 1
    assert second.deleted["glossary"] == 1
    assert list(GlossaryTerm.objects.values_list("slug", flat=True)) == ["overfitting"]
    assert Course.objects.get().content_hash != old_hash


def test_cnt_02_glossary_validation_errors(tmp_path: Path) -> None:
    bad_cases = [
        ("invalid slug", "terms:\n  - slug: Bad_Slug\n    term: T\n    definition: D\n"),
        (
            "duplicate slug",
            "terms:\n  - slug: a\n    term: A\n    definition: D\n"
            "  - slug: a\n    term: B\n    definition: D\n",
        ),
        (
            "duplicate term",
            "terms:\n  - slug: a\n    term: Bias\n    definition: D\n"
            "  - slug: b\n    term: bias\n    definition: D\n",
        ),
        (
            "unknown topic",
            "terms:\n  - slug: a\n    term: A\n    definition: D\n    topics: [M99]\n",
        ),
        ("empty definition", "terms:\n  - slug: a\n    term: A\n    definition: '   '\n"),
    ]
    for label, yaml_text in bad_cases:
        root = _minimal_course(
            tmp_path / label.replace(" ", "_"), lecture_body="Matn.", glossary_yaml=yaml_text
        )
        with pytest.raises(ContentError, match="glossary"):
            load_course(root)


def test_cnt_02_lecture_unknown_glossary_ref_raises_but_code_is_ignored(tmp_path: Path) -> None:
    # `lecture_body` ichida `[[yoq]]` bor -> xato
    root_bad = _minimal_course(
        tmp_path / "bad",
        lecture_body="Matn [[mavjud_emas]] havolasi.",
        glossary_yaml=DEFAULT_GLOSSARY,
    )
    with pytest.raises(ContentError, match="mavjud_emas"):
        load_course(root_bad)

    # [[matn|yoq]] shakli ham o'ng tarafini tekshiradi
    root_piped = _minimal_course(
        tmp_path / "piped",
        lecture_body="Matn [[Overfitting|noma_lum]] havolasi.",
        glossary_yaml=DEFAULT_GLOSSARY,
    )
    with pytest.raises(ContentError, match="noma_lum"):
        load_course(root_piped)

    # Kod blokida va inline backtick ichidagi [[...]] tekshirilmaydi
    root_ok = _minimal_course(
        tmp_path / "ok",
        lecture_body="Oddiy [[overfitting]] va inline `[[kod_ichida]]`.\n",
        glossary_yaml=DEFAULT_GLOSSARY,
    )
    apply(load_course(root_ok))


def test_cnt_02_real_content_glossary_imports_cleanly() -> None:
    repo_content = Path(__file__).resolve().parents[3] / "content"
    data = load_course(repo_content)
    assert len(data.glossary) >= 10


def test_cnt_02_glossary_api_search_idor_and_query_count() -> None:
    course = make_course()
    Topic.objects.create(course=course, code="M01", title="Kirish", order=1)
    GlossaryTerm.objects.create(
        course=course,
        slug="z-term",
        term="Z-score",
        definition="Standartlashtirish ko'rsatkichi.",
        example="(x - mu) / sigma",
        topics=["M01"],
    )
    GlossaryTerm.objects.create(
        course=course,
        slug="accuracy",
        term="Accuracy (aniqlik)",
        definition="To'g'ri bashoratlar ulushi.",
        topics=["M01"],
    )

    student = _approved(course)
    instructor = make_section(course=course).instructor
    admin = make_user(role=Role.ADMIN, direction=None)

    res = _client(student).get("/api/course/glossary")
    assert res.status_code == 200
    assert [t["slug"] for t in res.json()["terms"]] == ["accuracy", "z-term"]

    filtered = _client(student).get("/api/course/glossary?q=standart")
    assert filtered.status_code == 200
    assert [t["slug"] for t in filtered.json()["terms"]] == ["z-term"]

    assert _client(instructor).get("/api/course/glossary").status_code == 200
    assert _client(admin).get("/api/course/glossary").status_code == 200

    # IDOR: anonim, guruhsiz talaba, tasdiqlanmagan talaba, boshqa kurs foydalanuvchisi
    assert _client(None).get("/api/course/glossary").status_code in (401, 403)
    assert _client(make_user()).get("/api/course/glossary").status_code == 403
    pending = make_membership(section=make_section(course=course), student=make_user()).student
    assert _client(pending).get("/api/course/glossary").status_code == 403
    other_course = Course.objects.create(
        slug="other-course", title="Other", version="1.0", content_hash="0" * 64
    )
    foreign_student = _approved(other_course)
    foreign_instructor = make_instructor()
    assert _client(foreign_student).get("/api/course/glossary").status_code == 403
    assert _client(foreign_instructor).get("/api/course/glossary").status_code == 403

    # So'rovlar soni atamalar soniga bog'liq emas
    with CaptureQueriesContext(connection) as ctx_few:
        assert _client(student).get("/api/course/glossary").status_code == 200
    for i in range(10):
        GlossaryTerm.objects.create(
            course=course, slug=f"t{i}", term=f"Term {i}", definition=f"Def {i}"
        )
    with CaptureQueriesContext(connection) as ctx_many:
        assert _client(student).get("/api/course/glossary").status_code == 200
    assert len(ctx_many.captured_queries) == len(ctx_few.captured_queries)


@pytest.mark.django_db(transaction=True)
def test_cnt_02_glossary_migration_is_reversible() -> None:
    executor = MigrationExecutor(connection)
    executor.migrate([("courses", "0011_backfill_question_snapshot")])
    executor.loader.build_graph()
    executor.migrate([("courses", "0012_glossary_term")])
    executor.loader.build_graph()
    executor.migrate([("courses", "0011_backfill_question_snapshot")])
    executor.loader.build_graph()
    executor.migrate([("courses", "0012_glossary_term")])
    # Keyingi transaction testlari uchun sxema to'liq holatga qaytadi (#563: 0012 da to'xtash
    # boshqa ilovalarning courses'ga bog'liq migratsiyalarini qaytarilmagan holda qoldirardi).
    executor.loader.build_graph()
    executor.migrate(executor.loader.graph.leaf_nodes())
