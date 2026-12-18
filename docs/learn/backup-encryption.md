# Zaxira nusxani shifrlash — `age`

> Qaror: `docs/adr/0011-backup-encryption.md` (#549). Skript: `deploy/backup.sh`. Testlar:
> `backend/tests/test_adm_04_backup_deploy_scripts.py`.

## Nega shifrlash kerak?
Zaxira — butun baza: FIO, Hemis ID, baholar, loglar. Server ichida u `chmod 600` bilan himoyalangan, lekin zaxirani
**server tashqarisiga** (tashqi disk, boshqa kompyuter) nusxalash shart — server disk'i buzilsa zaxira ham ketadi.
Tashqi disk yo'qolsa yoki boshqa odam qo'liga tushsa, ochiq `.dump` faylni `pg_restore` bilan istalgan kishi o'qiydi.
Shifrlangan `.dump.age` esa yopiq kalitsiz — shunchaki tasodifiy baytlar.

## Ochiq va yopiq kalit (asimmetrik shifrlash)
```text
age-keygen  ──►  yopiq kalit  AGE-SECRET-KEY-1...   (faqat sizda: parol menejeri + USB; serverga QO'YILMAYDI)
                 ochiq kalit  age1...               (serverdagi .env: BACKUP_AGE_RECIPIENT)

backup:   pg_dump ──quvur──► age -r <ochiq kalit> ──► db-<sana>.dump.age      (ochiq kalit faqat QULFLAYDI)
restore:  db-<sana>.dump.age ──► age -d -i <yopiq kalit> ──quvur──► pg_restore (yopiq kalit OCHADI)
```
Asosiy g'oya: **server zaxirani qulflay oladi, lekin ocha olmaydi.** Hujumchi serverni egallasa ham eski
zaxiralarni o'qiy olmaydi (bazaning o'zi-ku ochiq, lekin tashqi disklardagi yillik nusxalar himoyalangan).
Parolli (simmetrik) shifrlashda parol cron uchun serverda turishi kerak edi — bu himoyani yo'q qiladi.

## Bir martalik sozlash
1. **O'z kompyuteringizda** (serverda emas): `sudo apt install age` (Windows: `winget install FiloSottile.age`).
2. Kalit juftligi: `age-keygen -o mlab-backup.key` — ekranga `Public key: age1...` chiqadi.
3. `mlab-backup.key` (yopiq kalit) ni **ikki joyda** saqlang: parol menejeri (fayl mazmuni) va USB/qog'oz seyfda.
   Yopiq kalit yo'qolsa — **barcha zaxiralar yo'qoladi**, tiklab bo'lmaydi.
4. Serverda: `sudo apt install age`, so'ng `/opt/mlab/.env` ga faqat ochiq kalit:
   `BACKUP_AGE_RECIPIENT=age1...` (ikki kalit bo'lsa — vergul bilan: asosiy va zaxira).
5. Sinov: `deploy/backup.sh backup` → `/opt/mlab/backups/db-<sana>.dump.age`.

Secret'lar chatga, issue'ga yoki repoga yozilmaydi. Ochiq kalit secret emas, lekin yopiq kalit — eng muhim secret.

## Tiklash
```bash
deploy/backup.sh list
deploy/backup.sh restore /opt/mlab/backups/db-<sana>.dump.age --identity /media/usb/mlab-backup.key --yes
```
Skript avval butun faylni yopiq kalit bilan tekshiradi (`age -d -o /dev/null`): kalit noto'g'ri yoki fayl buzilgan
bo'lsa — **hech narsa o'zgartirilmaydi**. Keyin joriy holatni zaxiralaydi, `web`/`caddy` ni to'xtatadi va
`age -d | pg_restore` — ochiq dump diskka tushmaydi. Tiklashdan keyin yopiq kalitni serverdan olib tashlang (USB'ni chiqaring).

## Oylik tiklash sinovi (ADM-04)
Alohida sinov muhitida (o'z kompyuteringiz): zaxirani nusxalang, `age -d -i mlab-backup.key db-<sana>.dump.age > /tmp/t.dump`,
`pg_restore -l /tmp/t.dump | head` (jadvallar ro'yxati chiqsa — zaxira ham, kalit ham ishlaydi), so'ng `shred -u /tmp/t.dump`.
Sinovsiz zaxira — zaxira emas; kalitsiz zaxira ham.

## Asosiy tushunchalar
1. **Asimmetrik shifrlash:** ochiq kalit qulflaydi, yopiq kalit ochadi.
2. **Oqimli shifrlash (quvur):** ochiq ma'lumot diskka umuman yozilmaydi.
3. **Autentifikatsiyalangan shifrlash (AEAD):** `age` har 64 KB bo'lakni MAC bilan tekshiradi — buzilgan yoki
   o'zgartirilgan fayl "ochilib" xato baza bermaydi, xato beradi.
4. **Fail fast:** `BACKUP_AGE_RECIPIENT` bo'lmasa zaxira umuman olinmaydi (ochiq zaxira "jim" yozilmaydi).

## Rasmiy hujjat va yaxshi manbalar
- https://age-encryption.org — `age` va format spetsifikatsiyasi (`age-encryption.org/v1`)
- https://github.com/FiloSottile/age — o'rnatish va misollar
- https://www.postgresql.org/docs/16/app-pgrestore.html

## Kichik mashq
Nega `backup.sh` dump'ning birinchi 5 baytini (`PGDMP`) shifrlashdan **oldin** tekshiradi? (Ishora: bo'sh dump
shifrlangandan keyin ham ~200 bayt bo'ladi. Javob: `test_adm_04_empty_or_foreign_dump_is_rejected`.)
