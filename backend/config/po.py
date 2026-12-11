"""NFR-14 (#562): `.po` → `.mo` kompilyatori (GNU gettext `msgfmt` o'rniga, bog'liqliksiz).

Django tarjimani faqat `.mo` dan o'qiydi. `compilemessages` GNU gettext'ni talab qiladi — u bulut
sessiyasida ham, ixcham Docker image'da ham yo'q. Shuning uchun `.mo` shu modul bilan hosil qilinadi
va repoda saqlanadi; test (`test_nfr_14_562_uz_messages`) `.po` bilan sinxronligini tekshiradi.

    cd backend && uv run python -m config.po locale/uz/LC_MESSAGES/django.po

Qo'llab-quvvatlanadi: `msgid`, `msgid_plural`, `msgstr`, `msgstr[n]`, ko'p qatorli satrlar,
`\\"`, `\\\\`, `\\n`, `\\t` escape'lari va izohlar. `msgctxt` va `#, fuzzy` — yo'q (kerak emas).
"""

from __future__ import annotations

import ast
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path

MO_MAGIC = 0x950412DE


@dataclass
class Entry:
    msgid: str = ""
    msgid_plural: str | None = None
    msgstr: list[str] = field(default_factory=list)


class PoError(ValueError):
    pass


def _unquote(token: str, lineno: int) -> str:
    token = token.strip()
    if len(token) < 2 or token[0] != '"' or token[-1] != '"':
        raise PoError(f"{lineno}-qator: satr qo'shtirnoqda bo'lishi kerak")
    value = ast.literal_eval(token)  # faqat satr literal — kod bajarilmaydi
    if not isinstance(value, str):
        raise PoError(f"{lineno}-qator: satr kutilgan")
    return value


def parse_po(text: str) -> list[Entry]:
    entries: list[Entry] = []
    current: Entry | None = None
    target: tuple[str, int] | None = None  # ("msgid" | "msgid_plural" | "msgstr", indeks)

    def append(value: str) -> None:
        assert current is not None  # noqa: S101 — chaqiruvchi kafolatlaydi
        assert target is not None  # noqa: S101
        kind, index = target
        if kind == "msgid":
            current.msgid += value
        elif kind == "msgid_plural":
            current.msgid_plural = (current.msgid_plural or "") + value
        else:
            current.msgstr[index] += value

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith('"'):
            if target is None:
                raise PoError(f"{lineno}-qator: davom satri kalit so'zsiz")
            append(_unquote(line, lineno))
            continue
        keyword, _, rest = line.partition(" ")
        if keyword == "msgid":
            current = Entry()
            entries.append(current)
            target = ("msgid", 0)
        elif current is None:
            raise PoError(f"{lineno}-qator: msgid'dan oldin {keyword}")
        elif keyword == "msgid_plural":
            target = ("msgid_plural", 0)
            current.msgid_plural = ""
        elif keyword == "msgstr" or keyword.startswith("msgstr["):
            index = 0 if keyword == "msgstr" else int(keyword[7:-1])
            if index != len(current.msgstr):
                raise PoError(f"{lineno}-qator: msgstr[{index}] tartibi buzilgan")
            current.msgstr.append("")
            target = ("msgstr", index)
        else:
            raise PoError(f"{lineno}-qator: noma'lum kalit so'z {keyword!r}")
        append(_unquote(rest, lineno))
    return entries


def compile_po(text: str) -> bytes:
    """GNU `.mo` (little-endian, hash jadvalisiz). Tarjimasizlari tashlanadi (msgfmt kabi)."""
    catalog: dict[bytes, bytes] = {}
    for entry in parse_po(text):
        if not all(entry.msgstr) and entry.msgid:
            continue
        source = entry.msgid
        if entry.msgid_plural is not None:
            source += "\0" + entry.msgid_plural
        catalog[source.encode()] = "\0".join(entry.msgstr).encode()
    keys = sorted(catalog)
    count = len(keys)
    originals_at = 7 * 4
    translations_at = originals_at + count * 8
    data_at = translations_at + count * 8
    table_o: list[int] = []
    table_t: list[int] = []
    blob = b""
    for key in keys:
        table_o += [len(key), data_at + len(blob)]
        blob += key + b"\0"
    for key in keys:
        value = catalog[key]
        table_t += [len(value), data_at + len(blob)]
        blob += value + b"\0"
    header = struct.pack("<7I", MO_MAGIC, 0, count, originals_at, translations_at, 0, data_at)
    return header + struct.pack(f"<{4 * count}I", *table_o, *table_t) + blob


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("Foydalanish: python -m config.po <fayl.po>", file=sys.stderr)
        return 2
    source = Path(argv[0])
    target = source.with_suffix(".mo")
    target.write_bytes(compile_po(source.read_text(encoding="utf-8")))
    print(f"{target}: tayyor")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main(sys.argv[1:]))
