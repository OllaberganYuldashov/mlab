#!/usr/bin/env bash
# content-private.sh — yopiq kontentni (MLab-content-private) public `content/` ustiga qo'yadi (ADR-0014).
# Foydalanish: scripts/content-private.sh <yopiq repo papkasi> [content papkasi (default: shu repodagi content/)]
#
# Avval yopiq repo tekshiriladi, keyin content/ dagi yopiq yo'llar o'chiriladi va yopiq repodan nusxalanadi.
# Takroriy chaqirish xavfsiz (natija bir xil). `drafts/`, `docs/`, `tests/` va boshqa papkalar nusxalanmaydi.
# Xabarlarda faqat fayl nomlari va sonlar: yashirin test yoki javob matni hech qachon chiqarilmaydi.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
fail() { echo "content-private: $*" >&2; exit 1; }

[ $# -ge 1 ] && [ $# -le 2 ] || fail "foydalanish: $0 <yopiq repo papkasi> [content papkasi]"
[ -d "$1" ] || fail "yopiq repo papkasi topilmadi: $1"
SRC="$(cd "$1" && pwd -P)"
DST="${2:-$ROOT/content}"
[ -f "$DST/course.yaml" ] || fail "content/ papkasi emas (course.yaml yo'q): $DST"
DST="$(cd "$DST" && pwd -P)"
[ "$SRC" != "$DST" ] || fail "yopiq repo va content/ bitta papka: $SRC"

# Yopiq yo'llar (content/ ga nisbatan). O'zgarsa — scripts/check-public-content.sh ham.
GROUPS_RE=(
  'labs/[^/]+/tests/hidden/.+'
  'labs/[^/]+/independent/tests/hidden/.+'
  'labs/[^/]+/solutions/.+'
  'labs/[^/]+/independent/solutions/.+'
  'labs/[^/]+/variants/[^/]+\.yaml'
  'topics/[^/]+/quiz\.aiken'
)
# Ixtiyoriy yopiq fayllar: bo'lsa nusxalanadi, yo'qligi xato emas (AI-10 — ustoz eslatmalari).
OPTIONAL_RE=(
  'labs/[^/]+/tutor\.yaml'
  'labs/[^/]+/independent/tutor\.yaml'
)
PRIVATE_RE="^($(IFS='|'; echo "${GROUPS_RE[*]}|${OPTIONAL_RE[*]}"))\$"

# Papkadagi labs/ va topics/ fayllari (va symlink'lar), nisbiy yo'l bilan.
list() { (cd "$1" && for d in labs topics; do [ ! -d "$d" ] || find "$d" \( -type f -o -type l \) -print; done | LC_ALL=C sort); }

# 1. Yopiq repo to'liq va kutilgan tuzilmada ekanini oldindan tekshiramiz — content/ ga hali tegilmaydi.
[ -z "$(find "$SRC/labs" "$SRC/topics" -type l -print -quit 2>/dev/null)" ] || fail "yopiq repoda symlink bor"
files="$(list "$SRC")"
for re in "${GROUPS_RE[@]}"; do
  grep -qE "^$re\$" <<<"$files" || fail "yopiq repo to'liq emas: '$re' ga mos fayl yo'q"
done
extra="$(grep -vE "$PRIVATE_RE" <<<"$files" || true)"
[ -z "$extra" ] || fail "yopiq repoda kutilmagan fayl (nusxalanmaydi): $(head -n 5 <<<"$extra" | tr '\n' ' ')"

# 2. Eski overlay fayllarini o'chirish: yopiq repodan olib tashlangan fayl content/ da qolib ketmasin.
removed=0
while IFS= read -r file; do
  [ -n "$file" ] || continue
  rm -f -- "$DST/$file"
  removed=$((removed + 1))
done < <(list "$DST" | grep -E "$PRIVATE_RE" || true)

# 3. Nusxalash.
copied=0
while IFS= read -r file; do
  mkdir -p -- "$DST/$(dirname "$file")"
  cp -- "$SRC/$file" "$DST/$file"
  copied=$((copied + 1))
done <<<"$files"
for d in labs topics; do find "$DST/$d" -type d -empty -delete; done

echo "content-private: $removed ta eski fayl o'chirildi, $copied ta fayl nusxalandi"
