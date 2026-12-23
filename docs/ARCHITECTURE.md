# ARCHITECTURE — L1 · MLab

> Manba: `docs/SRS.md` 3 va 8-bo'limlar, `docs/adr/0001-stack.md`. Skelet qurilgach Claude tafsilotlarni to'ldirib boradi.

## Umumiy ko'rinish

```text
 Talaba brauzeri                         O'qituvchi brauzeri
 ├─ React SPA                            ├─ React SPA: jonli panel, guruhlar, oynalar, jurnal
 ├─ Notebook (CodeMirror 6)              └─ WebSocket: holatlar, yordam navbati
 ├─ Pyodide Web Worker: kod va ko'rinadigan testlar
 └─ WebSocket: oyna ochildi, chat, natija
            │  HTTPS · WebSocket
 ┌──────────▼───────────────────── Universitet serveri (Ubuntu, 4 GB, GPU'siz) ─────────┐
 │ Caddy: HTTPS, SPA, statik, Pyodide fayllari                                          │
 │   ├── Django + DRF (gunicorn/uvicorn): API, Django Admin, AI proksi                   │
 │   └── Django Channels (ASGI): WebSocket, monitoring, chat                             │
 │ Celery worker ── navbat (Redis) ── Sandbox konteynerlar (tarmoqsiz, 512 MB, 60 s) ×2  │
 │ PostgreSQL 16          Redis 7 (channel layer, navbat, kesh)                          │
 └───────────────────────────────────────┬──────────────────────────────────────────────┘
                                         │ HTTPS, faqat savol va kod, ismsiz
                                   Gemini API (Google)
```

## Komponentlar

| Komponent | Vazifasi | Talablar |
| --- | --- | --- |
| `accounts` | User (Hemis ID login), rollar, rozilik, lockout, parol tiklash | AUTH, 7-bo'lim |
| `sections` | Guruh, a'zolik, qo'shilish tokeni va QR, guruh sozlamalari, kirish oynalari, nazorat rejimi | SEC, SET, ACC, INT |
| `courses` | Course, Topic, Lecture, Step, Quiz, Dataset; kontent importi | CNT, DAT |
| `labs` | Notebook holati, avtosaqlash, `mlab.load()`; paste qaydlari va halollik paneli (`labs/integrity.py`) | LAB, INT |
| `grading` | Assignment, Variant, Submission, sandbox navbati, ball, daraja tanlash; tushunish savollari va kod belgilari (`grading/code_flags.py`) | AGR, ADP, GRD-01..04, INT |
| `monitoring` | Talaba holati (plitka), yordam navbati, guruh grafigi; ActivityEvent va sessiyalar | MON, RPT |
| `chat` | Guruh chati, moderatsiya, e'lonlar | COM |
| `tutor` | AI provayder qatlami (fake, gemini), rejimlar, limitlar, log | AI |
| `certificates` | Sertifikat PDF, QR, tekshirish sahifasi, bekor qilish | GRD-05..07 |
| `reports` | Excel/PDF hisobotlar, talaba kartasi, "Mening ma'lumotlarim" | RPT |
| `audit` | AuditLog, tizim holati | ADM |
| `gamification` | XP, darajalar, nishonlar, guruh reytingi | GAM |

### Qatlamlar qoidasi (ARX-08, #556)

- View (`views*.py`, `*_views.py`) faqat HTTP qatlami: kirish, ruxsat, validatsiya, javob. Biznes mantiq va
  ilovalararo umumiy yordamchilar servis modullarida (`access.py`, `service.py`, `throttles.py`, `policy.py` ...).
- View **boshqa ilovaning view modulini (`views`, `views_*`, `*_views`) import qilmaydi** —
  `tests/test_arx_08_556_view_boundaries.py` (AST) tekshiradi (#556, #635). Talabaning guruhi va mavzusi —
  `apps/sections/access.approved_membership_topic`, ko'rinadigan guruhlar — `apps/sections/access.visible_sections`,
  `visible_section` (kursi bilan) va `visible_section_id` (begona — 404), rol to'plami
  `apps/accounts/permissions.STAFF_OR_INSTRUCTOR`, laboratoriya throttle'lari — `apps/labs/throttles.py`, eksport
  throttle'i — `apps/grading/throttles.py`, yakuniy natija shakli — `apps/grading/score_schema.py`.
- Ustoz-AI: `apps/tutor/service.py` (kvota, qulf, provayder), view — faqat HTTP (#632).

## Ma'lumotlar modeli

`docs/SRS.md` 3-bo'lim. Asosiy qoidalar:

- Vaqtlar `timestamptz`, ko'rsatish Asia/Tashkent.
- Ballar `Decimal(5,2)`; vaznlar kurs darajasida.
- Talaba bir vaqtda bitta faol `Membership` (qisman unikal indeks).
- Sozlamalar ikki darajada: kurs default → guruh override (`apps/sections/settings.effective_settings`).
- Kirish oynasi va topshirish: holat faqat `apps/sections/windows.window_state` va `apps/sections/policy.submission_policy`
  dan (`on_time`/`late`/`practice`/`closed`). ACC-06 shartnomasi: oyna yopilganda laboratoriya (I2) tugallanmagan ishni
  avtomatik saqlaydi; `closed`/`practice` paytida rasmiy topshirish qabul qilinmaydi, `late` — "kechikkan" belgisi bilan,
  `practice` — baholanmaydi. Jarima `apply_late_penalty` (Decimal, 0.01, yarmi yuqoriga).
- Kontent `content/` papkasida (Markdown + YAML), `import_content` bilan bazaga; versiya raqami saqlanadi.

## Tashqi integratsiyalar

Gemini API (server proksi orqali), GitHub Actions (CI/CD). R3: Google OAuth, SMTP.

## Deploy sxemasi

Docker Compose: `caddy`, `web` (ASGI), `worker` (Celery), `db`, `redis`; sandbox image alohida.
GitHub Actions: test → image build → deploy → smoke test. Usul (SSH yoki self-hosted runner) R0-15 da tanlanadi.
Zaxira: kunlik `pg_dump` + media, oylik tiklash sinovi (ADM-04).

## Xavfsizlik chegaralari

1. **Brauzer ↔ server:** hamma API obyekt darajasida ruxsat tekshiradi; sessiya cookie (HttpOnly, Secure, SameSite=Lax) + CSRF.
2. **Server ↔ sandbox:** talaba kodi faqat sandbox'da; konteyner tarmoqsiz; natija faqat ball va qisqa xabar.
3. **Server ↔ Gemini:** API kaliti faqat serverda; FIO va Hemis ID yuborilmaydi.
4. **Natijalarni ko'rsatish:** talaba chiqishi izolyatsiyalangan iframe va qat'iy CSP ichida.

## Kuzatuv

Strukturali JSON loglar (request id bilan), `/healthz` va `/readyz`, tizim holati sahifasi (ADM-03). Navbat uzunligi,
sandbox xatolari, 5xx va disk bo'yicha ogohlantirish (email) — #551 (NFR-17); alohida metrika tizimi yo'q.

> Alohida `integrity` ilovasi yo'q (#558, ARX-09): INT talablari `labs`, `grading` va `sections` ichida.

## RAM taqsimoti (taxminiy)

OS va Caddy ~500 MB; PostgreSQL ~500 MB; Redis ~150 MB; Django + Channels ~600 MB; Celery ~250 MB; sandbox 2 × 512 MB; zaxira ~500 MB.

`deploy/compose.prod.yaml` dagi `mem_limit` lar (yuqori chegara, #203, #548): db 896 MB, web 768 MB, redis 256 MB, caddy 128 MB,
worker 256 MB, beat 128 MB, sandbox-launcher 64 MB, sandbox konteynerlari 2 × 512 MB (iliq konteyner ham shu ikkitaning ichida, #727) — jami 3,44 GB, OS ga ≥ 500 MB (NFR-18, test bilan).
