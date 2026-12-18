#!/usr/bin/env bash
# deploy/backup.sh (R0-16, #549; ADM-04, NFR-08) — kunlik PostgreSQL zaxirasi (age bilan shifrlangan) va tiklash.
#   deploy/backup.sh backup                                   — shifrlangan zaxira, eskilarini o'chiradi
#   deploy/backup.sh list                                     — mavjud zaxiralar
#   deploy/backup.sh restore <fayl.dump.age> --identity <kalit> --yes
#                                                             — bazani shu zaxiradan TIKLAYDI (joriy ma'lumot ustiga)
# Shifrlash (ADR-0011): .env dagi BACKUP_AGE_RECIPIENT — faqat OCHIQ kalit(lar), vergul bilan. Yopiq kalit serverda
# saqlanmaydi: tiklashda --identity bilan beriladi (masalan USB'dan). Ochiq dump diskka hech qachon yozilmaydi.
# Muddati: MLAB_BACKUP_KEEP_DAYS (default 14). RPO <= 24 soat, RTO <= 4 soat (docs/learn/server.md).
# Media fayllar: hozir yo'q (talaba fayl yuklamaydi). Media paydo bo'lganda shu yerga qo'shiladi.
set -euo pipefail
# shellcheck source=deploy/lib.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

BACKUP_DIR="${MLAB_BACKUP_DIR:-/opt/mlab/backups}"
KEEP_DAYS="${MLAB_BACKUP_KEEP_DAYS:-14}"
[[ "$KEEP_DAYS" =~ ^[0-9]+$ ]] && [ "$KEEP_DAYS" -ge 1 ] || die "MLAB_BACKUP_KEEP_DAYS musbat butun son bo'lishi kerak"

# age X25519 ochiq kaliti: "age1" + 58 ta bech32 belgi.
AGE_RECIPIENT_RE='^age1[02-9ac-hj-np-z]{58}$'

require_age() {
  command -v age >/dev/null 2>&1 || die "age o'rnatilmagan: sudo apt install age (docs/learn/backup-encryption.md)"
}

# BACKUP_AGE_RECIPIENT: jarayon muhitidan, bo'lmasa .env dan. Har bir kalit uchun "-r <kalit>" (global massiv).
AGE_ARGS=()
load_recipients() {
  local raw="${BACKUP_AGE_RECIPIENT:-}" item
  local -a items
  [ -n "$raw" ] || raw="$(env_value BACKUP_AGE_RECIPIENT || true)"
  [ -n "$raw" ] || die "BACKUP_AGE_RECIPIENT yo'q: zaxira shifrlanmasdan olinmaydi (docs/learn/backup-encryption.md)"
  AGE_ARGS=()
  IFS=',' read -r -a items <<<"$raw"
  for item in "${items[@]}"; do
    item="${item// /}"
    [[ "$item" =~ $AGE_RECIPIENT_RE ]] || die "BACKUP_AGE_RECIPIENT noto'g'ri: faqat age ochiq kalitlari (age1...), vergul bilan"
    AGE_ARGS+=(-r "$item")
  done
}

# pg_dump -Fc chiqishi "PGDMP" bilan boshlanadi. Shifrlangan fayl bo'sh dump'da ham bo'sh bo'lmaydi,
# shuning uchun sarlavha shifrlashdan OLDIN tekshiriladi. `read -N` quvurdan aynan 5 bayt o'qiydi.
check_pgdump_magic() {
  local magic=""
  LC_ALL=C IFS= read -r -N 5 magic || true
  [ "$magic" = "PGDMP" ] || { echo "XATO: zaxira bo'sh yoki pg_dump formatida emas" >&2; return 1; }
  printf '%s' "$magic"
  cat
}

do_backup() {
  require_env_file
  require_age
  load_recipients
  umask 077
  mkdir -p "$BACKUP_DIR"
  local stamp out part
  stamp="$(TZ=Asia/Tashkent date +%Y%m%d-%H%M%S)"
  out="${BACKUP_DIR}/db-${stamp}.dump.age"
  part="${out}.part"
  # Ochiq dump faqat quvurda: pg_dump -> sarlavha tekshiruvi -> age -> .part (shifrlangan).
  # Yarim yozilgan zaxira hech qachon haqiqiy zaxira bo'lib qolmaydi: avval .part, keyin mv.
  if ! compose exec -T db sh -c 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' \
    | check_pgdump_magic | age "${AGE_ARGS[@]}" -o "$part"; then
    rm -f -- "$part"
    die "zaxira olinmadi (pg_dump yoki shifrlash muvaffaqiyatsiz)"
  fi
  [ -s "$part" ] || { rm -f -- "$part"; die "zaxira bo'sh chiqdi"; }
  mv -- "$part" "$out"
  # Eski zaxiralar: shu katalogdagi db-*.dump.age va #549 dan oldingi ochiq db-*.dump, KEEP_DAYS dan eski;
  # hech qachon eng oxirgisini emas.
  find "$BACKUP_DIR" -maxdepth 1 -type f \( -name 'db-*.dump.age' -o -name 'db-*.dump' \) \
    -mtime "+${KEEP_DAYS}" ! -newer "$out" -delete
  echo "Zaxira tayyor: ${out} ($(du -h "$out" | cut -f1))"
}

do_list() {
  ls -1t "$BACKUP_DIR"/db-*.dump.age "$BACKUP_DIR"/db-*.dump 2>/dev/null || echo "Zaxira yo'q"
}

do_restore() {
  local file="" identity="" confirm=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --yes) confirm="yes" ;;
      --identity)
        [ $# -ge 2 ] || die "--identity dan keyin yopiq kalit fayli yo'li kerak"
        identity="$2"
        shift
        ;;
      -*) die "noma'lum parametr '$1'. Foydalanish: restore <fayl> --identity <kalit> --yes" ;;
      *)
        [ -z "$file" ] || die "faqat bitta zaxira fayli beriladi"
        file="$1"
        ;;
    esac
    shift
  done
  [ -n "$file" ] && [ -f "$file" ] || die "zaxira fayli topilmadi: '${file}'"
  [ "$confirm" = "yes" ] || die "tiklash joriy bazani O'ZGARTIRADI. Tasdiqlash uchun oxiriga --yes qo'shing"

  local encrypted=0
  case "$file" in *.age) encrypted=1 ;; esac
  if [ "$encrypted" = 1 ]; then
    [ -n "$identity" ] || die "shifrlangan zaxira: yopiq kalit kerak — --identity <kalit-fayli>"
    [ -f "$identity" ] && [ -r "$identity" ] || die "yopiq kalit fayli topilmadi yoki o'qib bo'lmaydi: '${identity}'"
    require_age
    # Servislarga tegishdan OLDIN butun faylni tekshiramiz: kalit to'g'rimi, fayl buzilmaganmi (age MAC).
    age -d -i "$identity" -o /dev/null "$file" \
      || die "zaxirani deshifrlab bo'lmadi: kalit noto'g'ri yoki fayl buzilgan. Hech narsa o'zgartirilmadi"
  else
    echo "OGOHLANTIRISH: shifrlanmagan (eski, #549 dan oldingi) zaxira tiklanmoqda." >&2
  fi

  require_env_file
  echo "Tiklashdan oldin joriy holatning zaxirasi olinadi..."
  do_backup
  echo "web va caddy to'xtatiladi (foydalanuvchilar uchun texnik tanaffus)..."
  # #548: worker va beat ham — tiklash paytida bazaga yozmasin.
  compose stop caddy web worker beat
  # Deshifrlangan dump diskka yozilmaydi — to'g'ridan-to'g'ri pg_restore'ga quvur.
  local restore_cmd='pg_restore --clean --if-exists --no-owner -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
  if [ "$encrypted" = 1 ]; then
    age -d -i "$identity" "$file" | compose exec -T db sh -c "$restore_cmd"
  else
    compose exec -T db sh -c "$restore_cmd" <"$file"
  fi
  compose up -d web worker beat caddy
  "$REPO_DIR/deploy/smoke.sh"
  echo "Tiklash tugadi: ${file}"
}

case "${1:-backup}" in
  backup) do_backup ;;
  list) do_list ;;
  restore) shift; do_restore "$@" ;;
  *) die "noma'lum buyruq '${1}'. Foydalanish: backup | list | restore <fayl> --identity <kalit> --yes" ;;
esac
