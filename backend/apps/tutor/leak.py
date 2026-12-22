"""AI-11 (#724): ustoz javobida namunaviy yechim sizib chiqqanini aniqlash.

Usul — MOSS (Schleimer va b., 2003): kod tokenlarga bo'linadi va normallashtiriladi, `K` tokenli
bo'laklar (k-gram) xeshlanadi, yechimdan winnowing bilan barmoq izlari tanlanadi. Ko'rsatkich —
**yechim barmoq izlarining javobda uchraydigan ulushi** (0..1).

- Nega Jaccard emas: yechim yoniga ortiqcha kod qo'shilsa Jaccard pasayadi, yechim esa baribir
  ochilgan bo'ladi. Ulushga ortiqcha kod ta'sir qilmaydi.
- O'zgaruvchi nomi bo'lak ichida tartib raqami bilan almashtiriladi, shuning uchun nomini
  o'zgartirish yoki yechimning o'rtasidan olingan parcha natijani o'zgartirmaydi. Kutubxona nomlari
  (atribut, import, nomlangan argument) saqlanadi: umumiy sintaksis o'xshashlik bo'lib ko'rinmasin.
- Talabaning o'z kodida bor bo'laklar yechimdan chiqariladi: o'z kodini muhokama qilish — sizish
  emas.

Kod bajarilmaydi va import qilinmaydi — faqat `tokenize` va `ast.parse` (qisqa qatorlar uchun).
Bir marta yoziladi: chat va halollik (INT-07) uchun ham shu modul.
"""

from __future__ import annotations

import ast
import builtins
import io
import keyword
import re
import tokenize
import warnings
from collections.abc import Iterable, Iterator, Sequence
from hashlib import blake2b

K = 5  # tokenlar soni: bundan qisqa moslik hisobga olinmaydi
WINDOW = 4  # winnowing: K + WINDOW - 1 = 8 tokenli har umumiy bo'lak albatta topiladi
MIN_FINGERPRINTS = 4  # bundan kam bo'lak qolsa (talaba deyarli tugatgan) — solishtirilmaydi
MAX_STATEMENT = 40  # qator: blokdan tashqaridagi ko'p qatorli chaqiruv shundan uzun bo'lmaydi
MAX_LINE = 1_000  # belgi: bundan uzun qator kesiladi (kod emas yoki ataylab chalg'itish)

_FENCE = re.compile(r"^\s*(?:[-*>]\s+)*(`{3,}|~{3,})")
_LINE_PREFIX = re.compile(r"^\s*(?:(?:[-*>]|\d{1,2}[.)]|>>>|\.\.\.|In \[\d+\]:)\s+)*")
# Qavsi yopilmagan qator kod boshlanishimi: `x = f(`, `model.fit(`, `from a import (`.
_OPENER = re.compile(r"^(?:from\s+[\w.]+\s+import\b|[\w.]+\(|[\w.,\s\[\]\"']{1,200}=)")
_INLINE = re.compile(r"`([^`\n]+)`")
_KEPT_NAMES = frozenset(keyword.kwlist) | frozenset(dir(builtins))
_SKIPPED = frozenset(
    {
        tokenize.COMMENT,
        tokenize.NL,
        tokenize.NEWLINE,
        tokenize.INDENT,
        tokenize.DEDENT,
        tokenize.ENDMARKER,
        tokenize.ENCODING,
    }
)
_CODE_NODES = (
    ast.Assign,
    ast.AugAssign,
    ast.AnnAssign,
    ast.Import,
    ast.ImportFrom,
    ast.Call,
    ast.Subscript,
    ast.FunctionDef,
    ast.For,
    ast.While,
    ast.With,
    ast.Return,
)

Token = tuple[str, str]  # (tur, matn): "v" — o'zgaruvchi, "k" — o'zgarmas token


def extract_code(answer: str) -> str:
    """Javobdagi kod: ``` bloklari, `inline` parchalar va blokdan tashqaridagi kod qatorlari.

    Yopilmagan blok — matn oxirigacha kod. Blok tili (`python`, `text`) farq qilmaydi.
    """
    return "\n".join(line for _, line in _code_parts(answer))


def code_lines(answer: str, own_code: str = "") -> int:
    """AI-10 (#728): javobdagi kod qatorlari — bo'sh qator, izoh va talaba o'z qatorlarisiz.

    `inline` parcha faqat buyruq bo'lsa sanaladi (`x = f(y)`, `import a`): funksiya yoki o'zgaruvchi
    nomini aytish (`fit`, `len(df)`) kod yozib berish emas.
    """
    own = {"".join(line.split()) for line in own_code.splitlines()}
    count = 0
    for inline, line in _code_parts(answer):
        bare = "".join(line.split())
        if not bare or bare.startswith("#") or bare in own:
            continue
        if not inline or _is_statement(line.strip()):
            count += 1
    return count


def _code_parts(answer: str) -> list[tuple[bool, str]]:
    """(`inline` parchami, qator) — `extract_code` tartibida."""
    out: list[tuple[bool, str]] = []
    fence = ""
    open_brackets = 0  # blokdan tashqarida boshlangan ko'p qatorli ifoda
    left = 0
    for raw in answer.splitlines():
        line = raw[:MAX_LINE]
        match = _FENCE.match(line)
        if match and not fence:
            fence = match.group(1)[:3]
            open_brackets = 0
        elif match and match.group(1).startswith(fence):
            fence = ""
        elif fence:
            out.append((False, line))
        elif open_brackets > 0 and left > 0 and line.strip():
            out.append((False, line))
            open_brackets += _balance(line)
            left -= 1
        else:
            open_brackets = 0
            bare = _LINE_PREFIX.sub("", line, count=1).strip()
            if _is_code(bare):
                out.append((False, bare))
            elif _balance(bare) > 0 and _OPENER.match(bare):
                out.append((False, bare))
                open_brackets, left = _balance(bare), MAX_STATEMENT
            else:
                out.extend((True, part) for part in _INLINE.findall(line))
    return out


def _balance(line: str) -> int:
    return sum(line.count(c) for c in "([{") - sum(line.count(c) for c in ")]}")


def _parse(line: str) -> ast.Module | None:
    source = line + " pass" if line.endswith(":") else line
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # model matnidagi g'alati literal logni to'ldirmasin
            return ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None


def _is_code(line: str) -> bool:
    """Oddiy gap Python sifatida o'qilmaydi; bitta so'z esa o'qiladi — shuning uchun tugun turi."""
    if not line.startswith("import ") and not any(char in line for char in "=(["):
        return False
    tree = _parse(line)
    return tree is not None and any(isinstance(node, _CODE_NODES) for node in ast.walk(tree))


def _is_statement(line: str) -> bool:
    """Ifoda emas, buyruq: ta'minlash, import, `def`, `for` ..."""
    tree = _parse(line)
    return tree is not None and any(not isinstance(node, ast.Expr) for node in tree.body)


def _raw_tokens(code: str) -> Iterator[tokenize.TokenInfo]:
    """Qatorma-qator: buzuq yoki chala qator qolganini to'xtatmaydi (javobda parcha bor).

    Ko'p qatorli chaqiruv ham ishlaydi: `tokenize` xatodan oldingi tokenlarni beradi.
    """
    for line in code.splitlines():
        try:
            for token in tokenize.generate_tokens(io.StringIO(line[:MAX_LINE].strip()).readline):
                if token.type not in _SKIPPED and token.string.strip():
                    yield token
        except (tokenize.TokenError, SyntaxError):
            continue


def _tokens(code: str) -> list[Token]:
    raw = list(_raw_tokens(code))
    imported = _imported(raw)
    out: list[Token] = []
    depth = 0
    for i, token in enumerate(raw):
        text = token.string
        if text in "([{":
            depth += 1
        elif text in ")]}":
            depth = max(0, depth - 1)
        if token.type == tokenize.NUMBER:
            out.append(("k", "N"))
        elif token.type == tokenize.STRING:
            out.append(("k", "S"))
        elif token.type != tokenize.NAME:
            if text != ";":
                out.append(("k", text))
        else:
            attribute = i > 0 and raw[i - 1].string == "."
            argument = depth > 0 and i + 1 < len(raw) and raw[i + 1].string == "="
            kept = attribute or argument or text in imported or text in _KEPT_NAMES
            out.append(("k" if kept else "v", text))
    return out


def _imported(raw: Sequence[tokenize.TokenInfo]) -> frozenset[str]:
    """Import qilingan nomlar va import'siz parchada ham kutubxona nomiga o'xshaganlari.

    `LinearRegression`, `train_test_split(` — javobda import qatori bo'lmasligi mumkin, shuning
    uchun chaqirilayotgan nom ham saqlanadi (talaba funksiyasining nomi bo'lsa — zararsiz).
    """
    names: set[str] = set()
    line_has_import = False
    for i, token in enumerate(raw):
        if token.start[1] == 0:
            line_has_import = token.string in ("import", "from")
        if token.type != tokenize.NAME or token.string in _KEPT_NAMES:
            continue
        called = i + 1 < len(raw) and raw[i + 1].string == "("
        module = i + 1 < len(raw) and raw[i + 1].string == "." and token.string in _MODULES
        if line_has_import or called or module:
            names.add(token.string)
    return frozenset(names)


_MODULES = frozenset({"np", "pd", "plt", "sns", "st", "mlab", "sklearn", "numpy", "pandas"})


def _grams(tokens: Sequence[Token]) -> list[int]:
    """Har `K` tokenli bo'lak xeshi; o'zgaruvchilar bo'lak ichidagi tartibi bilan (V1, V2, ...)."""
    out = []
    for start in range(len(tokens) - K + 1):
        names: dict[str, str] = {}
        parts = [
            names.setdefault(text, f"V{len(names) + 1}") if kind == "v" else text
            for kind, text in tokens[start : start + K]
        ]
        digest = blake2b("\x1f".join(parts).encode(), digest_size=8).digest()
        out.append(int.from_bytes(digest, "big"))
    return out


def _winnow(grams: Sequence[int]) -> frozenset[int]:
    """Har `WINDOW` ta ketma-ket xeshdan eng kichigi."""
    if len(grams) <= WINDOW:
        return frozenset(grams)
    return frozenset(min(grams[i : i + WINDOW]) for i in range(len(grams) - WINDOW + 1))


def fingerprints(solution: str) -> frozenset[int]:
    return _winnow(_grams(_tokens(solution)))


def score(answer: str, solutions: Iterable[frozenset[int]], own_code: str = "") -> float:
    """Javob ochib bergan eng katta ulush (0..1). `solutions` — `fingerprints()` natijalari."""
    shown = set(_grams(_tokens(extract_code(answer))))
    if not shown:
        return 0.0
    own = set(_grams(_tokens(own_code)))
    best = 0.0
    for prints in solutions:
        hidden = prints - own
        if len(hidden) >= MIN_FINGERPRINTS:
            best = max(best, len(hidden & shown) / len(hidden))
    return best
