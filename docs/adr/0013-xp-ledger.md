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

## Darajalar va nishonlar (GAM-02, GAM-03 — #577, 2026-12-18)

Chegaralar va shartlar **bitta joyda** — `backend/apps/gamification/rules.py` (testlar shu jadvalni tekshiradi);
quyidagi jadval — uning qisqa nusxasi. O'zgarsa — avval kod, keyin shu bo'lim.

**Daraja** — jami XP (`SUM(amount)`) dan sof funksiya, saqlanmaydi (qoida o'zgarsa qayta hisoblash shart emas).
Kurs ~22 mavzu × ~70 XP + mustaqil ishlar ≈ 1 800 XP.

| Daraja | XP dan | Unvon (SRS GAM-02) |
| --- | --- | --- |
| 1–3 | 0, 50, 120 | Data Explorer |
| 4–6 | 200, 300, 420 | Junior ML Engineer (~3 mavzu) |
| 7–9 | 560, 720, 900 | ML Engineer (~8 mavzu) |
| 10–12 | 1100, 1350, 1600 | ML Researcher (~16 mavzu) |

**Nishon** — `Badge(student, code, awarded_at)`, `UNIQUE (student, code)` + `CHECK code IN (...)`. XP hodisasidan
keyin **o'sha qulf va tranzaksiya ichida** tekshiriladi (`service._grant_badges`) — parallel so'rovda ham ikki marta
berilmaydi. Shartlar XP ledger'idan olinadi, shuning uchun preview, mashq va javob kutayotgan urinish nishon
bermaydi (ular XP hodisasi yaratmaydi). `awarded_at` — shartni bajargan hodisa vaqti (backfill'da asl vaqt).

| Kod | Shart |
| --- | --- |
| `first_lab` | Birinchi rasmiy baholangan laboratoriya (`lab_submitted` hodisasi) |
| `perfect_lab` | Laboratoriyaning rasmiy urinishida 100% (eng yuqori ball = maksimum) |
| `perfect_quiz` | Mavzu testida 100% |
| `five_lectures` | 5 ta `lecture_completed` |
| `first_independent` | Birinchi rasmiy baholangan mustaqil topshiriq |
| `streak_3_weeks` | Ketma-ket 3 hafta (dushanba–yakshanba, Asia/Tashkent) kamida bitta XP hodisasi |

- Nishon XP bermaydi va bahoga ta'sir qilmaydi; hozircha faqat qo'shiladi (olib tashlash yo'q).
- **API:** `GET /api/me/xp` ga `level`, `title`, `level_xp`, `next_level_xp`, `badges` (barcha nishonlar belgilangan
  tartibda, olinmaganida `awarded_at = null`; `name` va `condition` — backend tarjimasi). O'qituvchi shu blokni talaba
  kartasida (`GET /api/sections/{id}/students/{sid}/card` → `xp`, RPT-06 ruxsatlari bilan) ko'radi.
- Mavjud ma'lumot: `backfill_xp` XP bilan birga nishonlarni ham beradi (idempotent).

## Guruh reytingi (GAM-04..07 — #578, 2026-12-18)

Qoidalar bitta joyda — `backend/apps/gamification/leaderboard.py`.

- **API:** `GET /api/sections/{id}/leaderboard?period=week|month|semester&around=me` — `top` (3), `rows`
  (hammasi yoki `around=me` bilan o'z o'rningizdan ±5; reytingda bo'lmasangiz — oxirgi 5 ta), `count`, `me`
  (faqat talaba: `rank`, `xp`, `gap_to_next`, `hidden`, `next_lab`). Sozlama: `GET/PATCH /api/me/gamification`
  (`hide_from_leaderboard`), `GamificationSettings` jadvali — qator yo'q bo'lsa standart (ko'rinadi).
- **Davrlar** (Asia/Tashkent kunlari, ledger'dagi `day`): `week` — joriy hafta dushanba–yakshanba (nishondagi
  "hafta" bilan bir xil), `month` — joriy kalendar oy, `semester` — guruh yaratilgan kundan bugungacha (guruhda
  semestr sanalari yo'q; bir guruh = bir semestr). Standart — `week`.
- **Ishtirokchi:** guruhning tasdiqlangan a'zosi va davrda `SUM(amount) > 0` (GAM-06). Boshqa guruh yoki
  kutayotgan/chiqarilgan a'zo — yo'q.
- **Teng XP:** bir xil o'rin, keyingisi o'tkazib yuboriladi ("1, 2, 2, 4"); teng o'rinlar ichida ism, keyin ID
  bo'yicha (barqaror). `gap_to_next` — o'zidan yuqori eng yaqin XP gacha farq; 1-o'rinda `null`.
- **Maxfiylik (GAM-07):** qatorlarda faqat `rank`, `name` (FIO — guruh chatida ham ko'rinadi), `xp`, `is_me`;
  Hemis ID, rasm, kontakt va foydalanuvchi ID yo'q. Yashiringan talaba boshqalarga — o'qituvchiga ham —
  ko'rinmaydi va o'rin band qilmaydi; o'zi uchun ro'yxatga qo'shiladi (o'z o'rnini ko'radi). O'qituvchi talabaning
  XP'sini talaba kartasida baribir ko'radi (RPT-06).
- **Ruxsat:** talaba — faqat o'z tasdiqlangan guruhi, o'qituvchi — o'z guruhlari, admin — hammasi; aks holda 404.
- **"Keyingi laboratoriya":** tartibdagi birinchi mavzu — laboratoriyasi bor, rasmiy topshirilmagan, qat'iy
  ketma-ketlik (ACC-13) bilan yopiq emas va kirish oynasi hozir ochiq.
- **Unumdorlik:** reyting — bitta agregat so'rov (`Membership` subquery + `SUM` + sozlama LEFT JOIN); so'rovlar
  soni guruh hajmiga bog'liq emas (test). Ledger indeksi `(student, day)` davr filtrini qoplaydi.
