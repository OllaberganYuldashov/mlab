# ruff: noqa: RUF001, RUF002, RUF003 — kirill harflari (ism transliteratsiyasi) ataylab.
"""AI-04: provayderga shaxsiy ma'lumot ketmasin.

Server so'rovga hech qachon FIO, Hemis ID yoki email qo'shmaydi (`TutorPrompt` da bunday
maydon yo'q).
Talaba ularni savol yoki kod izohiga o'zi yozgan bo'lsa ham — yuborishdan oldin almashtiriladi:
o'z FIO qismlari (butun so'z, katta-kichik harfdan qat'i nazar), o'z Hemis ID'si, har qanday email.
Pastki chiziq ham so'z chegarasi (`qodirov_bekzod`); Hemis ID bo'sh joy yoki chiziqcha bilan ham.
#411: har qanday 12 xonali raqam (boshqa talabaning Hemis ID'si) → `[id]`, telefon (+998 yoki
mahalliy `90 123 45 67`) → `[tel]`; ismdagi apostrof har qanday variantda mos keladi; Python
kalit so'zi bo'lgan ism qismi (`Is`, `As`) kodni buzmaslik uchun olinmaydi.
#495: guruh o'qituvchisi va a'zolarining ismlari ham (`section_names`); har ism lotin va kirill
yozuvida (`cyrillic_pattern`: sh→ш, o'→ў/у, q→қ/к, h→ҳ/х ...) va o'zbek kelishik/egalik
qo'shimchalari bilan ("Bekzodga", "Бекзоднинг") mos keladi. Builtin nomlari (`len`, `range`)
olinmaydi.
Bu — eng yaxshi urinish (best-effort): boshqa guruhdagi odam ismi, laqab yoki kamdan-kam
transliteratsiya varianti tozalanmaydi (qoldiq xavf — `docs/SECURITY.md`); asosiy himoya — server
o'zi shaxsiy maydon qo'shmaydi.
"""

from __future__ import annotations

import builtins
import keyword
import re
from collections.abc import Iterable

from apps.accounts.models import User
from apps.sections.models import Membership, Section

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Telefon: +998 XX XXX XX XX (ajratgichlar ixtiyoriy) yoki mahalliy `90 123 45 67`
# (mahalliyda ajratgich shart — koddagi oddiy sonlar tegilmasin).
_PHONE = re.compile(
    r"(?<![\w.])(?:\+?998[\s-]?\(?\d{2}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}"
    r"|\(?\d{2}\)?[\s-]\d{3}[\s-]\d{2}[\s-]\d{2})(?!\d)"
)
# Hemis ID shaklidagi har qanday 12 xonali raqam (bo'sh joy/chiziqcha bilan ham); kasr qismi emas.
_ANY_ID = re.compile(r"(?<![\d.])\d(?:[\s-]?\d){11}(?!\d)")
# O'zbek apostrofi variantlari (U+0027, U+02BB, U+02BC, U+2018, U+2019, U+0060):
# ismda bittasi bo'lsa — matnda istalgani mos keladi.
_APOSTROPHES = "'ʻʼ‘’`"
_APOSTROPHE = f"[{_APOSTROPHES}]"
_MIN_NAME_PART = 2
# Harf yoki raqam emas (pastki chiziq — chegara): `\w` `_` ni so'z belgisi deb hisoblaydi.
_BEFORE = r"(?<![^\W_])"
_AFTER = r"(?![^\W_])"


# O'zbek kelishik, egalik va ko'plik qo'shimchalari (lotin va kirill); ketma-ket 3 tagacha.
_SUFFIXES = (
    "lari",
    "larning",
    "lar",
    "ning",
    "niki",
    "dagi",
    "dan",
    "dek",
    "day",
    "ga",
    "ka",
    "qa",
    "ni",
    "da",
    "ta",
    "tan",
    "man",
    "san",
    "miz",
    "siz",
    "mi",
    "jon",
    "xon",
    "cha",
    "im",
    "ing",
    "i",
)
_SUFFIXES_CYR = (
    "лари",
    "ларнинг",
    "лар",
    "нинг",
    "ники",
    "даги",
    "дан",
    "дек",
    "дай",
    "га",
    "ка",
    "қа",
    "ни",
    "да",
    "та",
    "тан",
    "ман",
    "сан",
    "миз",
    "сиз",
    "ми",
    "жон",
    "хон",
    "ча",
    "им",
    "инг",
    "и",
)
_SUFFIX = "(?:" + "|".join(sorted({*_SUFFIXES, *_SUFFIXES_CYR}, key=len, reverse=True)) + "){0,3}"
# Kod so'zlari ism sifatida olinmaydi (kodni buzmaslik uchun): Python builtin'lari va keng
# tarqalgan qisqartmalar.
_CODE_WORDS = frozenset(name.lower() for name in dir(builtins)) | {"np", "pd", "df", "plt", "data"}

# O'zbek lotin → kirill (regex bo'lagi). Avval ikki harfli birikmalar.
_LAT_CYR_PAIRS = (
    ("o'", "[ўу]"),
    ("g'", "[ғг]"),
    ("sh", "ш"),
    ("ch", "ч"),
    ("yo", "ё"),
    ("yu", "ю"),
    ("ya", "я"),
    ("ye", "[еэ]"),
    ("ts", "ц"),
)
_LAT_CYR = {
    "a": "а",
    "b": "б",
    "d": "д",
    "e": "[еэ]",
    "f": "ф",
    "g": "г",
    "h": "[ҳх]",
    "i": "и",
    "j": "ж",
    "k": "к",
    "l": "л",
    "m": "м",
    "n": "н",
    "o": "о",
    "p": "п",
    "q": "[қк]",
    "r": "р",
    "s": "с",
    "t": "т",
    "u": "у",
    "v": "в",
    "x": "х",
    "y": "[йи]",
    "z": "з",
}


def cyrillic_pattern(latin: str) -> str:
    """Lotin yozuvidagi ism qismi uchun kirill regex'i ("Shohjahon" → Шоҳжаҳон/Шохжахон)."""
    text = re.sub(_APOSTROPHE, "'", latin.lower())
    out: list[str] = []
    i = 0
    while i < len(text):
        pair = text[i : i + 2]
        mapped = next((cyr for lat, cyr in _LAT_CYR_PAIRS if lat == pair), None)
        if mapped is not None:
            out.append(mapped)
            i += 2
            continue
        ch = text[i]
        if ch in _LAT_CYR:
            out.append(_LAT_CYR[ch])
        elif ch not in "'":
            out.append(re.escape(ch))
        i += 1
    # Rus yozuvi: "Шамсиева" (ие), "Кучкоров" (у, к).
    return "".join(out).replace("и[еэ]", "и[йи]?[еэ]")


def _name_parts(full_name: str, *, others: bool = False) -> list[str]:
    parts = {p.strip(f'.,"(){_APOSTROPHES}') for p in full_name.split()}
    return [
        p
        for p in parts
        if len(p) >= _MIN_NAME_PART
        and not keyword.iskeyword(p.lower())
        and not keyword.issoftkeyword(p.lower())
        and not (others and p.lower() in _CODE_WORDS)
    ]


def _name_pattern(part: str) -> str:
    return _APOSTROPHE.join(re.escape(piece) for piece in re.split(_APOSTROPHE, part))


def _names_regex(own: str, others: Iterable[str]) -> re.Pattern[str] | None:
    parts = set(_name_parts(own, others=False))
    for name in others:
        parts.update(_name_parts(name, others=True))
    if not parts:
        return None
    alternatives: set[str] = set()
    for part in parts:
        alternatives.add(_name_pattern(part))
        if re.fullmatch(rf"[A-Za-z{_APOSTROPHES}-]+", part):
            alternatives.add(cyrillic_pattern(part))
    body = "|".join(sorted(alternatives, key=len, reverse=True))
    return re.compile(rf"{_BEFORE}(?:{body}){_SUFFIX}{_AFTER}", re.IGNORECASE)


def section_names(section: Section) -> list[str]:
    """Guruh o'qituvchisi va a'zolari (har qanday holatdagi so'rov) FIO'lari — #495."""
    members = Membership.objects.filter(section=section).values_list(
        "student__full_name", flat=True
    )
    return [section.instructor.full_name, *members]


def redact(text: str, user: User, others: Iterable[str] = ()) -> str:
    if not text:
        return text
    text = _EMAIL.sub("[email]", text)
    if user.hemis_id:
        loose = r"[\s-]?".join(re.escape(ch) for ch in user.hemis_id)
        text = re.sub(loose, "[id]", text)
    text = _PHONE.sub("[tel]", text)
    text = _ANY_ID.sub("[id]", text)
    names = _names_regex(user.full_name, others)
    if names is not None:
        text = names.sub("[ism]", text)
    return text
