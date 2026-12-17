# Gamifikatsiya: XP ledger (GAM-01) darsi

> Qaror: `docs/adr/0013-xp-ledger.md`. Kod: `backend/apps/gamification/` (`models.py`, `service.py`, `views.py`,
> `management/commands/backfill_xp.py`). Testlar: `backend/tests/gamification/test_gam_01_xp.py`.

## 1. Nega hisoblagich emas, ledger

`User.xp += 10` — eng oddiy yo'l, lekin uchta savolga javob bermaydi: *bu XP qaysi hodisa uchun?* (takrorni qanday
ushlaymiz), *haftada qancha olindi?* (reyting davri) va *xato bo'lsa qanday tuzatamiz?*. Ledger — har hodisa bitta
qator: `(talaba, tur, manba ID, points, amount, kun)`. Jami — `SUM(amount)`, haftalik — `SUM ... WHERE day BETWEEN`.
Bank hisobi ham shunday: qoldiq emas, operatsiyalar saqlanadi.

## 2. Idempotentlik — unikal kalit bilan

Bitta hodisa bir necha marta kelishi tabiiy: talaba "Keyingi" tugmasini ikki marta bosadi, Celery vazifani qayta
yetkazadi, `backfill_xp` ikkinchi marta ishga tushadi. Shuning uchun "bir marta" kodda `if` bilan emas, **bazada**:
`UNIQUE (student, kind, source_id)`. Kod avval borligini tekshiradi (qulf ostida), baza esa oxirgi himoya.

Manba ID hodisa ma'nosiga qarab tanlanadi: "ma'ruza yakunlandi" — mavzu ID'si (mavzu uchun bir marta), "ball oshdi" —
urinish ID'si (har oshish alohida hodisa).

## 3. Mijozga ishonmaslik

`POST /api/xp {"event": "lab_done"}` yo'q va bo'lmaydi: talaba brauzer konsolidan uni 1000 marta yuboradi. XP faqat
server **o'z holatini o'zgartirgan joyda** yoziladi — ma'ruza progressi, test yakuni, baholash natijasi — va o'sha
tranzaksiya ichida. Talabaning API'da qila oladigani faqat `GET /api/me/xp`.

## 4. Poyga va qulf

Kunlik chegara (150 XP) — "o'qi, so'ng yoz" amali: ikkita parallel tranzaksiya ikkalasi ham "bugun 145" ni o'qib, 10 dan
qo'shsa — 165. Yechim: bitta talabaning XP yozuvlari `pg_advisory_xact_lock(576, student_id)` ostida. Bu jadvaldagi
qatorga emas, *raqamga* qulf: boshqa talabalarni bloklamaydi va tranzaksiya tugashi bilan o'zi bo'shaydi.

## 5. Vaqt: qaysi kun?

Server UTC'da ishlaydi, talaba esa Toshkentda yashaydi. Soat 00:30 (Toshkent) — UTC bo'yicha hali kechagi kun.
Kun `at.astimezone(ZoneInfo("Asia/Tashkent")).date()` bilan hisoblanadi (AI limitlari — `tutor/quota.py` bilan bir xil)
va `day` ustunida saqlanadi. Test aynan shu chegarani tekshiradi.

## 6. Append-only va tuzatish

`UPDATE` va `DELETE` DB trigger'i bilan rad etiladi (audit jurnali naqshi). Xato XP bo'lsa — o'chirilmaydi, yangi
"tuzatish" hodisasi yoziladi. Shuning uchun tarix har doim tekshiriladigan.

## 7. Ikkinchi darajali tizim asosiyni buzmasin

XP — o'yin elementi, baho — rasmiy hujjat. Ikkita qoida:
- `grading.final` va jurnal `gamification` ni import qilmaydi (test AST bilan tekshiradi).
- Celery'dagi baholashda XP savepoint ichida: XP jadvali bilan muammo bo'lsa ham baho saqlanadi, log'da
  `xp.award_failed` chiqadi, `manage.py backfill_xp` keyin tiklaydi (idempotent bo'lgani uchun xavfsiz).

## 8. Daraja — saqlanmaydigan, hisoblanadigan qiymat (GAM-02, #577)

Daraja jami XP dan **sof funksiya** (`rules.level_for`): bazada ustun yo'q. Shuning uchun chegaralar
o'zgarsa migratsiya va qayta hisoblash shart emas — keyingi so'rovda yangi daraja. Qoida: hosila
qiymatni saqlamang, agar uni arzon hisoblash mumkin bo'lsa (bu yerda — bitta `SUM`).

## 9. Nishon — "bir marta" ikki qavat bilan (GAM-03, #577)

1. **Qulf:** nishon XP hodisasi bilan bir xil `pg_advisory_xact_lock` ostida tekshiriladi — ikki parallel
   so'rov bir vaqtda "hali yo'q" deb ko'rmaydi.
2. **DB:** `UNIQUE (student, code)` — kodda xato bo'lsa ham ikkinchi qator yozilmaydi.

Shartlar XP ledger'idan olinadi (masalan, `lab_submitted` hodisasi bor — `first_lab`). Foyda: preview,
mashq va javob kutayotgan urinish XP bermagani uchun nishon ham bermaydi — qoida takrorlanmaydi.

Tuzoq (`drf-spectacular`): `inline_serializer(name, fields)` maydonlar lug'atini **bo'shatadi** (DRF
metaclass maydonlarni `pop` qiladi). Bitta lug'atdan ikkita serializer yasasangiz, ikkinchisi bo'sh — sxemada
"No response body". Yechim: bitta serializer obyekti (`gamification/schema.py: XpOut`) ikki joyda.

## 10. Reyting: teng o'rinlar, maxfiylik va N+1 (GAM-04..07, #578)

- **Teng XP** — "musobaqa" tartibi: 30, 20, 20, 10 → o'rinlar 1, 2, 2, 4. Tartib barqaror bo'lishi uchun teng
  o'rinlar ichida ism va ID bo'yicha saralanadi (har so'rovda bir xil ko'rinish).
- **Ma'lumot minimalligi:** javobda faqat ism, XP va o'rin. "Yashirinish" — boshqalar ro'yxatidan olib tashlash
  (o'rinlar ham qayta hisoblanadi), lekin talabaning o'ziga ko'rinadi. Test javob JSON'ida Hemis ID va ID
  yo'qligini tekshiradi.
- **So'rovlar soni:** `Membership` subquery + `SUM` + sozlama `LEFT JOIN` — bitta so'rov. Test kichik va katta
  guruhda so'rovlar sonini solishtiradi (`CaptureQueriesContext`) — N+1 bo'lsa darhol qizil.
- **Davr chegarasi:** XP kuni (`day`) Toshkent bo'yicha yozilgan, shuning uchun "hafta" filtri oddiy
  `day BETWEEN dushanba AND yakshanba` — vaqt zonasi hisobi yozish paytida bir marta.

## 11. O'zingiz sinab ko'ring

```bash
cd backend
uv run pytest tests/gamification -q --no-cov
uv run python manage.py backfill_xp   # ikkinchi marta — "0 ta yangi"
```

Savol: nega "ball oshishi" XP'si `amount` emas, `points` bo'yicha hisoblanadi? (Javob: chegara tufayli
berilmagan XP keyingi kuni "qaytib kelmasin" — ADR-0013.)
