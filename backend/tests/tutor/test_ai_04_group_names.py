"""AI-04 (#495): guruh o'qituvchisi va a'zolari ismlari ham provayderga ketmaydi.

Talaba savolda kursdoshi yoki o'qituvchisi ismini lotin yoki kirill yozuvida, o'zbek qo'shimchalari
bilan yozishi mumkin ("Bekzodga", "Бекзоднинг"). Faqat o'ylab topilgan ismlar; provayder — `fake`.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

import pytest
from django.core.cache import cache

from apps.accounts.models import User
from apps.tutor.privacy import cyrillic_pattern, redact, section_names
from apps.tutor.providers import fake
from tests.accounts.factories import make_user
from tests.labs.test_lab_05_autosave import _approved, _client
from tests.sections.factories import decide_membership, make_membership, make_section

pytestmark = pytest.mark.django_db

URL = "/api/labs/M01/tutor"


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    cache.clear()
    fake.calls.clear()
    fake.responses.clear()
    yield
    fake.responses.clear()
    cache.clear()


@pytest.fixture
def student() -> User:
    return make_user(full_name="Karimov Sardor")


OTHERS = ["Qo'chqorov Bekzod Elyor o'g'li", "Shamsiyeva G'unchaxon"]


@pytest.mark.parametrize(
    ("text", "leaked"),
    [
        ("Bekzod aytdi, loss kamaymayapti", "bekzod"),
        ("Bekzodga yordam berdim", "bekzod"),
        ("Bekzodning kodida xato bor", "bekzod"),
        ("QO'CHQOROVLARGA ham ko'rsatdim", "qo"),
        ("Qoʻchqorovdan so'radim", "qo"),
        ("G'unchaxonning daftari", "unchaxon"),
        ("Shamsiyeva opa tushuntirdi", "shamsiyeva"),
        ("Бекзод айтди", "бекзод"),
        ("Бекзодга ёрдам бердим", "бекзод"),
        ("Қўчқоровнинг коди", "чқоров"),
        ("Кучкоров коди", "кучкоров"),
        ("Элёр бугун йўқ", "элёр"),
        ("Шамсиева опа", "шамсиева"),
        ("Ғунчахон айтди", "унчахон"),
    ],
)
def test_ai_04_group_names_latin_cyrillic_and_suffixes_masked(
    student: User, text: str, leaked: str
) -> None:
    out = redact(text, student, OTHERS)
    assert leaked not in out.lower(), out
    assert "[ism]" in out


def test_ai_04_own_name_with_suffix_and_cyrillic_masked(student: User) -> None:
    out = redact("Sardorman, Каримовнинг савол", student)
    assert "sardor" not in out.lower()
    assert "каримов" not in out.lower()


@pytest.mark.parametrize(
    "code",
    [
        "import numpy as np\nnp.mean(x)\nprint(len(data), range(2))",
        "df = pd.DataFrame({'sardorbek_test': [1]})",  # boshqa so'z ichida — tegilmaydi
        "for i in range(3):\n    pass",
    ],
)
def test_ai_04_code_not_broken_by_group_names(student: User, code: str) -> None:
    others = ["Len Data", "Range Print", "Pd Np"]  # builtin/kod so'zlari — ism sifatida olinmaydi
    assert redact(code, student, others) == code


def test_ai_04_cyrillic_pattern_digraphs() -> None:
    assert re.fullmatch(cyrillic_pattern("Shohjahon"), "Шоҳжаҳон", re.IGNORECASE)
    assert re.fullmatch(cyrillic_pattern("Shohjahon"), "Шохжахон", re.IGNORECASE)
    assert re.fullmatch(cyrillic_pattern("Yoqubov"), "Ёқубов", re.IGNORECASE)
    assert re.fullmatch(cyrillic_pattern("Erkin"), "Эркин", re.IGNORECASE)
    assert re.fullmatch(cyrillic_pattern("Yulduz"), "Юлдуз", re.IGNORECASE)
    assert re.fullmatch(cyrillic_pattern("Chori"), "Чори", re.IGNORECASE)


def test_ai_04_section_names_include_instructor_and_members_only() -> None:
    section = make_section()
    member = decide_membership(make_membership(section=section, student=make_user())).student
    pending = make_membership(section=section, student=make_user()).student
    stranger = make_membership(section=make_section(), student=make_user()).student
    names = section_names(section)
    assert section.instructor.full_name in names
    assert member.full_name in names
    assert pending.full_name in names
    assert stranger.full_name not in names


def test_ai_04_endpoint_masks_classmate_and_instructor_names() -> None:
    lab = _approved()
    instructor = lab.section.instructor
    instructor.full_name = "Rahimova Dilnoza"
    instructor.save(update_fields=["full_name"])
    classmate = make_user(full_name="Tojiboyev Jasur")
    decide_membership(make_membership(section=lab.section, student=classmate))
    question = "Jasurga Dilnoza opa aytgan gradientni tushuntiring. Тожибоевнинг коди ишламайди"
    code = "# Rahimovaning misoli\nloss = 0"
    response = _client(lab.student).post(URL, {"question": question, "code": code}, format="json")
    assert response.status_code == 200
    prompt = fake.calls[0]
    sent = f"{prompt.question}\n{prompt.code}".lower()
    for leaked in ("jasur", "dilnoza", "тожибоев", "rahimova"):
        assert leaked not in sent, sent
    assert "gradientni" in sent
    assert "loss = 0" in sent
