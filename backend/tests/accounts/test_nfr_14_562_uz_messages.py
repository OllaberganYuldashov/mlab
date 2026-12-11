"""NFR-14, AUTH-01, AUTH-04 (#562): DRF va Django parol validatorlari xabarlari o'zbekcha.

Tarjimalar — `backend/locale/uz/LC_MESSAGES/django.po`; `.mo` shu fayldan `config/po.py` bilan
kompilyatsiya qilinadi (msgfmt shart emas) va repoda saqlanadi — test sinxronlikni tekshiradi.
"""

from __future__ import annotations

import secrets
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth.password_validation import password_validators_help_texts
from django.core.cache import cache
from rest_framework.test import APIClient

from config.po import PoError, compile_po, parse_po
from config.po import main as po_main
from tests.accounts.factories import make_direction

pytestmark = pytest.mark.django_db

LOCALE = Path(settings.BASE_DIR) / "locale" / "uz" / "LC_MESSAGES"
ENGLISH = ("This ", "Ensure ", "Authentication ", "You do not", "Not found", "Your password")


@pytest.fixture(autouse=True)
def _clear_throttle() -> None:
    cache.clear()


def _register(**overrides: object) -> dict[str, list[str]]:
    data: dict[str, object] = {
        "hemis_id": "123456789012",
        "full_name": "Oʻgʻiloy Gʻaniyeva",
        "direction": make_direction().pk,
        "password": secrets.token_urlsafe(12),
        "consent": True,
        "policy_version": settings.PRIVACY_POLICY_VERSION,
    }
    data.update(overrides)
    res = APIClient().post("/api/auth/register", data, format="json")
    assert res.status_code == 400, res.content
    body: dict[str, list[str]] = res.json()
    return body


def _assert_uzbek(messages: list[str]) -> None:
    assert messages
    for text in messages:
        assert not text.startswith(ENGLISH), text


def test_nfr_14_562_short_common_numeric_password_is_uzbek() -> None:
    errors = _register(password="12345678")["password"]
    _assert_uzbek(errors)
    assert any("juda keng tarqalgan" in e for e in errors)
    assert any("faqat raqamlardan" in e for e in errors)
    short = _register(password="a1b2")["password"]
    assert any("kamida 8 ta belgi" in e for e in short)


def test_nfr_14_562_password_similar_to_full_name_is_uzbek() -> None:
    errors = _register(password="ogiloyganiyeva")["password"]
    _assert_uzbek(errors)
    assert any("FIO" in e and "o'xshash" in e for e in errors)


def test_nfr_14_562_blank_null_and_length_messages_are_uzbek() -> None:
    body = _register(full_name="", hemis_id=None)
    _assert_uzbek(body["full_name"])
    _assert_uzbek(body["hemis_id"])
    assert body["full_name"] == ["Bu maydon bo'sh bo'lishi mumkin emas."]
    assert body["hemis_id"] == ["Bu maydon null bo'lishi mumkin emas."]


def test_nfr_14_562_auth_and_permission_messages_are_uzbek() -> None:
    anon = APIClient().get("/api/auth/me")
    assert anon.status_code in (401, 403)
    _assert_uzbek([anon.json()["detail"]])
    missing = APIClient().get("/api/certificates/verify/" + "x" * 32)
    assert missing.status_code == 404
    _assert_uzbek([missing.json()["detail"]])


def test_nfr_14_562_help_texts_are_uzbek() -> None:
    _assert_uzbek(password_validators_help_texts())


def test_nfr_14_562_mo_is_compiled_from_po() -> None:
    po = (LOCALE / "django.po").read_text(encoding="utf-8")
    assert (LOCALE / "django.mo").read_bytes() == compile_po(po), (
        "django.mo eskirgan: uv run python -m config.po locale/uz/LC_MESSAGES/django.po"
    )
    entries = parse_po(po)
    untranslated = [e.msgid for e in entries if e.msgid and not all(e.msgstr)]
    assert untranslated == []


@pytest.mark.parametrize(
    "bad",
    [
        'msgstr "x"',  # msgid'siz
        '"davom"',  # kalit so\'zsiz davom satri
        'msgid "a"\nmsgstr[1] "b"',  # tartib buzilgan
        "msgid a",  # qo'shtirnoqsiz
        'msgid "a"\nfoo "b"',  # noma'lum kalit so'z
    ],
)
def test_nfr_14_562_po_parser_rejects_malformed(bad: str) -> None:
    with pytest.raises(PoError):
        parse_po(bad)


def test_nfr_14_562_po_cli_writes_mo(tmp_path: Path) -> None:
    import gettext

    source = tmp_path / "django.po"
    source.write_text(
        'msgid ""\nmsgstr "Plural-Forms: nplurals=1; plural=0;\\n"\n\n'
        '# izoh\nmsgid "Hi \\"x\\""\nmsgstr ""\n"Salom \\"x\\""\n\n'
        'msgid "Skip"\nmsgstr ""\n',
        encoding="utf-8",
    )
    assert po_main([str(source)]) == 0
    assert po_main([]) == 2
    with (tmp_path / "django.mo").open("rb") as fh:
        catalog = gettext.GNUTranslations(fh)
    assert catalog.gettext('Hi "x"') == 'Salom "x"'
    assert catalog.gettext("Skip") == "Skip"  # tarjimasiz — msgfmt kabi tashlanadi
