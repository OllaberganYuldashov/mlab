# ADR-0011: Zaxira nusxani shifrlash (age)

- **Sana:** 2026-12-16
- **Holat:** Qabul qilindi (#549, audit #535 S-07; talab egasi tomonidan 2026-12-10 da tasdiqlangan)

## Kontekst
`deploy/backup.sh` har kuni `pg_dump -Fc` ni `/opt/mlab/backups/` ga ochiq holda yozardi: barcha FIO, Hemis ID,
baholar va loglar shifrlanmagan faylda. SRS 7-bo'lim va `docs/learn/server.md` zaxirani server tashqarisiga
(tashqi disk, boshqa kompyuter) nusxalashni talab qiladi — u yerda fayl serverning ruxsatlari bilan himoyalanmaydi.
Talab: zaxira shifrlangan bo'lsin, ochiq dump diskka tushmasin, **yopiq kalit serverda saqlanmasin** (server
buzilsa ham eski zaxiralar o'qilmasin), tiklash oddiy bo'lsin.

## Variantlar

| Variant | Afzallik | Kamchilik |
| --- | --- | --- |
| A. `age` (X25519 + ChaCha20-Poly1305, `apt install age`) | Ochiq kalit bilan shifrlash: serverda faqat ochiq kalit (`age1...`), yopiq kalit — tashqarida; kalit bitta qator, sozlash yo'q; oqimli (quvur bilan, diskka ochiq dump tushmaydi); har 64 KB bo'lak MAC bilan — buzilgan fayl aniqlanadi; bir nechta qabul qiluvchi (`-r` ×N); Ubuntu 22.04+ rasmiy paketi | Yangi vosita (kichik, Go'da yozilgan, BSD-3); `gpg` dan kamroq tanish |
| B. `gpg --encrypt` (OpenPGP) | Hamma joyda bor; tanish | Kalit halqasi (keyring), `trust` sozlamalari, agent — cron'da noaniq xatolar; ko'p rejim va eski algoritmlar (xato sozlash oson); kalit eksport/import murakkab |
| C. `gpg --symmetric` yoki `openssl enc` (parol) | Kalit juftligi yo'q | Parol serverda (cron uchun) saqlanadi — server buzilsa barcha zaxiralar ochiladi; `openssl enc` da autentifikatsiya yo'q (buzilish sezilmaydi) |
| D. Shifrlanmagan, disk darajasida (LUKS) | Ilova o'zgarmaydi | Faqat o'chirilgan disk uchun himoya; server tashqarisidagi nusxa ochiq qoladi |

## Qaror
**A — `age`.** Serverdagi `.env` da faqat `BACKUP_AGE_RECIPIENT` (bitta yoki vergul bilan bir nechta ochiq kalit;
masalan asosiy va zaxira kalit). `backup.sh`:
- `BACKUP_AGE_RECIPIENT` yo'q yoki noto'g'ri (`age1` + 58 bech32 belgi emas) — `pg_dump` dan oldin to'xtaydi (fail fast);
  `AGE-SECRET-KEY-...` (yopiq kalit) adashib yozilsa ham rad etiladi;
- `pg_dump -Fc | <PGDMP sarlavha tekshiruvi> | age -r ... -o db-<sana>.dump.age.part` → `mv`; ochiq dump faqat quvurda;
- tiklash: `restore <fayl.dump.age> --identity <yopiq-kalit-fayli> --yes`; servislarga tegishdan oldin butun fayl
  `age -d -o /dev/null` bilan tekshiriladi (kalit to'g'rimi, fayl butunmi), so'ng `age -d | pg_restore` (diskka yozilmaydi);
- o'tish davri: eski ochiq `db-*.dump` lar `list` da ko'rinadi, `--identity` siz tiklanadi (ogohlantirish bilan) va
  muddati o'tgach o'chadi.

## Oqibatlar
- Serverga `age` o'rnatiladi (`docs/learn/server.md`, 1-qadam). Yo'q bo'lsa `backup.sh` va demak `deploy.sh` to'xtaydi.
- **Yopiq kalit yo'qolsa — barcha zaxiralar yo'qoladi.** Kalit kamida ikki joyda (parol menejeri va USB/qog'oz)
  saqlanadi; oylik tiklash sinovi yopiq kalit bilan qilinadi (`docs/learn/backup-encryption.md`).
- Kalit almashtirish: yangi juftlik → `.env` da yangi ochiq kalit; eski zaxiralar eski yopiq kalit bilan ochiladi
  (14 kun o'tgach eski kalit kerak bo'lmaydi, server tashqarisidagi nusxalar uchun saqlanadi).
- Testlar (`backend/tests/test_adm_04_backup_deploy_scripts.py`) soxta `age` bilan: CI runner'da `age` yo'q;
  haqiqiy `age` bilan aylanish qo'lda tekshirildi (binar dump, noto'g'ri kalit).
