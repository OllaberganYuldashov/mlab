# ADR-0013: XP hisobi — append-only ledger va server tasdiqlagan hodisalar (GAM-01)

- **Sana:** 2026-12-17
- **Holat:** Qabul qilindi
- **Issue:** #576 (GAM-01). Keyingilari: #577 (darajalar, nishonlar), #578 (reyting API), #608/#609 (UI).
- **Raqam:** 0011 — #658 (zaxira, `needs:owner`), 0012 — Locust; shuning uchun 0013.

## Kontekst

Egasining 2026-12-10 talabi (II-4, SRS GAM-01): talaba o'quv harakatlari uchun XP oladi. Shartlar:
XP **faqat server tasdiqlagan hodisalardan**, bitta hodisa uchun bir marta, kunlik chegara bilan va **rasmiy
bahoga ta'sirsiz**. XP keyin darajalar, nishonlar va guruh reytingiga (GAM-02..07) asos bo'ladi, shuning
uchun hisob tekshiriladigan va qayta hisoblanadigan bo'lishi kerak. CLAUDE.md 3: yangi ilova — faqat ADR bilan.

## Variantlar

| Variant | Afzallik | Kamchilik |
| --- | --- | --- |
| A. `User.xp` hisoblagich ustuni | Oddiy, o'qish arzon | Takrorni ushlab bo'lmaydi (qaysi hodisa hisoblangan?), poyga, tarix yo'q — reyting davri (hafta/oy) hisoblanmaydi |
| B. **Append-only ledger** `XpEvent` (talaba, tur, manba ID) unikal | Idempotent (unikal kalit), tarix va davr bo'yicha yig'indi, backfill va audit oson | Yig'indi `SUM` bilan (indeks kerak), ko'proq qator |
| C. XP'ni har safar mavjud ma'lumotdan hisoblash (view) | Saqlash yo'q | Kunlik chegara va "qachon olingan" tarixiy emas; har so'rovda og'ir agregat |
| D. Mijoz hodisalari (`POST /xp {event}`) | Frontend uchun oson | Ishonib bo'lmaydi: talaba so'rovni qo'lda yuborib XP "yig'adi" |

## Qaror

**B — `apps.gamification` ilovasi va append-only `XpEvent` ledger'i.**

- Ustunlar: `student`, `kind`, `source_id`, `points` (qoida bo'yicha), `amount` (chegaradan keyin yozilgani,
  `0 <= amount <= points`), `day` (Asia/Tashkent sanasi), `created_at`.
- **Idempotentlik:** `UNIQUE (student, kind, source_id)` + `INSERT ... ON CONFLICT DO NOTHING`. Bir hodisa ikki marta
  kelsa (takroriy so'rov, Celery qayta yetkazishi, backfill) — bitta qator.
- **Append-only:** UPDATE va DELETE DB trigger bilan rad etiladi (audit jurnali naqshi, ADM-02). Tuzatish —
  faqat yangi hodisa.
- **Mijozga ishonilmaydi:** XP yozadigan endpoint yo'q. XP faqat server o'z holatini o'zgartirgan joyda, **o'sha
  tranzaksiya ichida** yoziladi: ma'ruza progressi (`courses.progress`), test yakuni (`courses.quiz._finalize` —
  topshirish va muddati o'tgani), baholash natijasi (`grading.service.grade`) va tushunish javobi (`answer`).
  Signal emas, aniq chaqiruv: baholash `QuerySet.update()` bilan yozadi — `post_save` signali kelmaydi.
- **Poyga:** bitta talabaning hodisalari `pg_advisory_xact_lock(576, student_id)` ostida — kunlik chegara va
  "ball oshishi" yig'indisi parallel so'rovlarda ham oshib ketmaydi. Qulf tranzaksiya oxirida o'zi bo'shaydi.

### XP qoidalari

| Hodisa (`kind`) | Qachon | XP (`points`) | Manba (`source_id`) |
| --- | --- | --- | --- |
| `lecture_completed` | Ma'ruzaning oxirgi qadami birinchi marta ko'rildi | 10 | mavzu |
| `quiz_submitted` | Mavzu testining birinchi yakunlangan urinishi (muddati o'tib yopilgani ham) | 10 | mavzu |
| `quiz_score` | Yakunlangan urinish eng yaxshi natijani oshirdi | har 10% uchun 1 (jami ≤ 10) | urinish |
| `lab_submitted` | Topshiriqning birinchi rasmiy baholangan urinishi | 20 | topshiriq |
| `lab_score` | Rasmiy urinish eng yuqori ballni oshirdi | har 5% uchun 1 (jami ≤ 20) | urinish |
| `independent_submitted` | Mustaqil topshiriqning birinchi rasmiy baholangan urinishi | 15 | topshiriq |

- **Rasmiy** urinish — tekshiruvi tugagan (`done`), mashq (`practice`) emas va tushunish savoli (INT-02)
  javob kutmayotgan. Savol kutilayotgan urinish XP'ni javobdan keyin oladi (ball yarmiga tushishi mumkin).
- **Ball oshishi** pog'onali: urinish X uchun maqsad = `pog'ona(eng yaxshi natija, X gacha bo'lgan rasmiy
  urinishlar)`, beriladigan = maqsad − shu topshiriq/test bo'yicha avval qayd etilgan `points`. Jami hech qachon
  maksimumdan oshmaydi; past ball XP'ni kamaytirmaydi (ledger faqat qo'shiladi).
- **Kunlik chegara:** 150 XP (Asia/Tashkent kuni, `tutor/quota.py` bilan bir xil). Chegaradan keyingi hodisa ham
  qayd etiladi, lekin `amount` = qolgan qism (0 gacha) — keyingi kuni "qaytadan" hisoblanmaydi va farming
  foydasiz. Qoida o'zgarsa — shu ADR yangilanadi.
- **Ko'rib chiqish rejimi (AGR-10):** `preview` urinishlari (o'qituvchi) XP bermaydi.
- **Rasmiy bahoga ta'sirsiz:** `grading.final` va jurnal `gamification` ni o'qimaydi (test AST bilan tekshiradi).
- **Mavjud ma'lumot:** `manage.py backfill_xp` — o'tgan hodisalarni asl vaqti va tartibida o'tkazadi
  (idempotent, qayta ishga tushirish xavfsiz).
- **API:** `GET /api/me/xp` — `total`, `today`, `daily_cap`, `remaining_today` (faqat o'zi, talaba).

## Oqibatlar

- Reyting (GAM-04/05) davr bo'yicha `SUM(amount) WHERE day BETWEEN ...` — `(student, day)` indeksi bilan.
  Darajalar (GAM-02) — `total` dan sof funksiya.
- XP hodisasi asosiy yozuv bilan bitta tranzaksiyada: ma'ruza va test so'rovlarida XP yozilmasa, asosiy amal ham
  bekor (yarim holat yo'q). Istisno — Celery'dagi baholash: baho muhimroq, shuning uchun XP savepoint ichida;
  DB xatosida baho saqlanadi, `xp.award_failed` log'i yoziladi va `backfill_xp` keyin tiklaydi.
- Ledger o'sadi (~talaba × mavzu × 4 qator — 30 talaba × 20 mavzu ≈ 2 400 qator/guruh) — muammo emas.
- Qoida o'zgarishi o'tgan XP'ni o'zgartirmaydi (append-only); kerak bo'lsa — egasining qarori bilan alohida
  "tuzatish" hodisasi.
