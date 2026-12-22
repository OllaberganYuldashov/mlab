#!/usr/bin/env bash
# check-public-content.sh — public repoda yopiq kontent kuzatilmasligini tekshiradi (ADR-0014).
# Foydalanish: scripts/check-public-content.sh [repo papkasi (default: shu repo)]
#
# Git kuzatayotgan fayllar tekshiriladi, shuning uchun .gitignore ostidagi lokal overlay xato bermaydi.
# Xato: yopiq yo'ldagi fayl, istalgan joydagi quiz.aiken, content/ da `ANSWER:` qatori yoki variantda `answer` kaliti.
# Faqat fayl nomlari chiqariladi (public CI logi hammaga ochiq). Chiqish kodi: 0 — toza, 1 — yopiq kontent bor.
set -euo pipefail

REPO="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
top="$(git -C "$REPO" rev-parse --show-toplevel)" || { echo "check-public-content: git repo emas: $REPO" >&2; exit 1; }
cd "$top"

# Yopiq yo'llar scripts/content-private.sh bilan bir xil; variants/ da kengaytmadan qat'i nazar.
PATHS_RE='^content/labs/[^/]+/(independent/)?(tests/hidden|solutions)/|^content/labs/[^/]+/variants/|^content/labs/[^/]+/(independent/)?tutor\.ya?ml$|(^|/)quiz\.aiken$'

# git grep: 0 — topildi, 1 — topilmadi, boshqasi — haqiqiy xato (jim o'tkazilmaydi).
tracked_grep() {
  local rc=0
  git grep --cached -lIE "$@" || rc=$?
  [ "$rc" -le 1 ] || { echo "check-public-content: git grep xatosi ($rc)" >&2; exit 1; }
}

files="$(git -c core.quotePath=false ls-files)"
by_path="$(grep -E "$PATHS_RE" <<<"$files" || true)"
by_answer="$(tracked_grep '^[[:space:]]*ANSWER[[:space:]]*:' -- content)"
by_key="$(tracked_grep "(^|[^[:alnum:]_])answer[\"']?[[:space:]]*:" -- ':(glob)content/**/variants/**' ':(glob)content/**/*variant*')"

status=0
report() {
  [ -n "$2" ] || return 0
  status=1
  echo "XATO: $1 — $(wc -l <<<"$2" | tr -d ' ') ta fayl:" >&2
  head -n 20 <<<"$2" | sed 's/^/  /' >&2
}
report "yopiq yo'ldagi fayl kuzatilmoqda" "$by_path"
report "content/ da ANSWER: qatori" "$by_answer"
report "variantda answer kaliti" "$by_key"
if [ "$status" -ne 0 ]; then
  echo "Yopiq kontent MLab-content-private reposida turadi (docs/adr/0014-private-content.md)." >&2
  exit 1
fi
echo "check-public-content: public repoda yopiq kontent yo'q"
