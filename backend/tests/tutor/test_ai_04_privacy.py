"""AI-04 (#411): `redact()` — boshqa ID/telefonlar, apostrof variantlari, Python kalit so'zlari.

Faqat soxta ma'lumot (factory, o'ylab topilgan ism va raqamlar). Provayder chaqirilmaydi.
"""

from __future__ import annotations

import pytest

from apps.accounts.models import User
from apps.tutor.privacy import redact
from tests.accounts.factories import make_user

pytestmark = pytest.mark.django_db


@pytest.fixture
def student() -> User:
    user = make_user()
    user.full_name = "G'ulomov Bekzod Is o'g'li"
    user.save(update_fields=["full_name"])
    return user


@pytest.mark.parametrize(
    "text",
    [
        "Do'stimning Hemis ID'si 987654321098, unga ham yordam bering",
        "ID: 9876 5432 1098",
        "ID: 9876-5432-1098.",
        "(987654321098)",
    ],
)
def test_ai_04_other_hemis_like_ids_masked(student: User, text: str) -> None:
    out = redact(text, student)
    assert "[id]" in out
    assert "5432" not in out


@pytest.mark.parametrize(
    "text",
    [
        "Telefonim +998 90 123 45 67",
        "tel: +998901234567",
        "+998 (90) 123-45-67 ga qo'ng'iroq",
        "998-90-123-45-67",
        "raqam 90 123 45 67",
        "(90) 123-45-67",
    ],
)
def test_ai_04_phone_numbers_masked(student: User, text: str) -> None:
    out = redact(text, student)
    assert "[tel]" in out
    assert "123" not in out
    assert "45" not in out.replace("[tel]", "")


@pytest.mark.parametrize("variant", ["'", "ʻ", "ʼ", "‘", "’", "`"])
def test_ai_04_apostrophe_variants_of_own_name_masked(student: User, variant: str) -> None:
    text = f"Men G{variant}ulomov, savolim bor"
    out = redact(text, student)
    assert "ulomov" not in out
    assert "[ism]" in out


def test_ai_04_apostrophe_in_stored_name_variant(student: User) -> None:
    student.full_name = "Gʻulomov Bekzod"
    student.save(update_fields=["full_name"])
    assert redact("G'ULOMOV yozdi", student) == "[ism] yozdi"


def test_ai_04_python_keywords_not_treated_as_name(student: User) -> None:
    code = "for x in items:\n    if x is None or y:\n        import a as b"
    assert redact(code, student) == code


def test_ai_04_code_numbers_not_masked(student: User) -> None:
    """Kod va savoldagi oddiy sonlar (12 xonali bo'lmagan, kasr qismi) buzilmaydi."""
    code = "lr = 0.123456789012\nn = 12345678901\nbig = 1234567890123\nshape = (90, 123)"
    assert redact(code, student) == code


def test_ai_04_own_data_still_masked(student: User) -> None:
    text = f"{student.hemis_id} va bekzod, pochta a.b@mail.uz"
    out = redact(text, student)
    assert student.hemis_id not in out
    assert "bekzod" not in out.lower()
    assert "a.b@mail.uz" not in out
