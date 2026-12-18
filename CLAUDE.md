# CLAUDE.md — L1 · MLab

> Bu faylni Claude har bir sessiya boshida o'qiydi. To'liq ish qoidalari va skill jadvali: `docs/PLAYBOOK.md`;
> run protokoli, hisobot va label'lar: `docs/prompts/nightly-run.md`; qizil chiroq: `docs/RECOVERY.md`.
> Talablarning yagona manbai: `docs/SRS.md` (SRS v2, egasi tomonidan 2026-11-22 da tasdiqlangan).

## 1. Loyiha

- **ID va nom:** L1 · MLab — Machine Learning fanini o'qitish uchun interaktiv platforma.
- **Maqsad:** bakalavr talabalariga ML fanini brauzerdagi laboratoriya, avtomatik baholanadigan topshiriqlar,
  moslashuvchan variantlar va real vaqt monitoringi orqali o'qitadigan yopiq (private) platforma.
- **Foydalanuvchilar:** super admin, admin, o'qituvchi (instructor), talaba, mehmon (faqat sertifikat tekshirish).
- **Stack:** `docs/adr/0001-stack.md`. Qisqasi: Django 5 + DRF, Django Channels + Redis, Celery, PostgreSQL 16;
  React + TypeScript (Vite), CodeMirror 6, Pyodide (Web Worker); Docker sandbox; Caddy; Gemini API (almashtiriladigan qatlam).
- **Asosiy hujjatlar:** `docs/SRS.md`, `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/BACKLOG.md` (relizlar — SRS 9-bo'lim),
  `docs/PROGRESS.md` (joriy reliz va holat), `docs/CODEMAP.md` (kod xaritasi).

## 2. Til

- Hujjatlar, PR tavsifi, `docs/learn/` darslari va izohlar **o'zbek tilida** (lotin).
- Interfeys matnlari o'zbek tilida, alohida tarjima fayllarida (`frontend/src/i18n/uz.json`, backend `locale/`) — R3 da rus tili qo'shiladi.
- Kod, identifikatorlar va commit sarlavhasi **ingliz tilida** (Conventional Commits: `feat:`, `fix:`, `test:`, `docs:`, `chore:`, `refactor:`).
- Talab ID'lari (masalan, `AUTH-02`) commit, PR va testlarda ko'rsatiladi: `test_auth_02_lockout_after_5_failures`.

## 3. Repo tuzilmasi

```text
backend/            Django loyihasi (config/, apps/*), pyproject.toml (uv)
frontend/           React + TypeScript (Vite), npm
sandbox/            Avtobaholovchi konteyner image'i va runner
content/            Kurs kontenti kod sifatida: course.yaml, topics/, labs/, quizzes/, datasets/
deploy/             compose.prod.yaml, Caddyfile, backup skriptlari
compose.yaml        Lokal servislar (PostgreSQL, Redis)
docs/               Hujjatlar (SRS, PRD, ARCHITECTURE, adr/, learn/ ...)
```

Django ilovalari (`backend/apps/`): `accounts`, `sections`, `courses`, `labs`, `grading`, `monitoring`,
`chat`, `tutor`, `certificates`, `reports`, `audit`, `gamification` (INT — `labs`, `grading`, `sections` ichida). Yangi ilova faqat ADR bilan.

## 4. Buyruqlar

| Vazifa | Buyruq |
| --- | --- |
| Backend bog'liqliklari | `cd backend && uv sync` (Python 3.12 — `.python-version`; yo'q bo'lsa uv o'zi o'rnatadi) |
| Frontend bog'liqliklari | `cd frontend && npm ci` (Node 22; lockfile bo'yicha) |
| Lokal servislar | Bulutda: `service postgresql start && service redis-server start` (setup skript ham qiladi). Kompyuterda: `docker compose up -d db redis` (R0-03) |
| Migratsiyalar | `cd backend && uv run python manage.py migrate` (env o'zgaruvchilari kerak, pastga qarang) |
| Migratsiya to'liqligi | `cd backend && uv run python manage.py makemigrations --check --dry-run` |
| Backend testlari | `cd backend && uv run pytest` (coverage ≥ 85% shu yerda tekshiriladi; `config.settings.test` soxta default'lar bilan) |
| Frontend testlari | `cd frontend && npm test -- --run --coverage` (coverage ≥ 85% `vite.config.ts` da) |
| E2E | `cd frontend && npx playwright test --trace off` (o'zi `build` + `preview` ni ishga tushiradi; bulutda Chromium oldindan o'rnatilgan) |
| Frontend build | `cd frontend && npm run build` |
| Lint va format | `cd backend && uv run ruff check . && uv run ruff format --check .`; `cd frontend && npm run lint` |
| Type check | `cd backend && uv run mypy .`; `cd frontend && npm run typecheck` |
| Zaifliklar | `cd backend && uv run pip-audit --skip-editable`; `cd frontend && npm audit --audit-level=high` |
| Deploy tekshiruvi | `cd backend && uv run python manage.py check --deploy --settings=config.settings.prod` (prod env bilan) |
| Kontent importi | `cd backend && uv run python manage.py import_content ../content` (R0-13) |
| Ishga tushirish | `cd backend && uv run python manage.py runserver` va `cd frontend && npm run dev` |

> `manage.py` default `config.settings.dev` ni ishlatadi va majburiy env'siz ishga tushmaydi (fail fast):
> `SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, `ALLOWED_HOSTS` — soxta qiymatlari `.env.example`da.
> CI: `.github/workflows/ci.yml` (nomi `ci`), job'lar `backend` va `frontend`.

## 5. Qat'iy qoidalar

1. **main'ga hech qachon push qilma.** Har task `claude/` bilan boshlanadigan branch'da, natija PR.
   **Merge faqat `scripts/merge-if-green.sh <PR>` orqali** (egasining 2026-11-22 qarori; skript merge-gate, ci, secret-scan
   va boshqa tekshiruvlar yashil bo'lmasa merge qilmaydi). Boshqa yo'l (`gh api .../merge`, `gh pr merge`, MCP, veb) taqiqlangan.
   `needs:owner` PR'ni (himoyalangan fayllar: workflow'lar, `.claude/settings.json`, `CLAUDE.md`, `docs/SRS.md`,
   `docs/RECOVERY.md`, `deploy/`, shu skript) faqat egasi merge qiladi; PR tavsifida "Nega himoyalangan fayl o'zgardi"
   bo'limi (2026-11-22 tanlovi "B"). Tekshiruvni o'tkazish uchun testni o'chirish, `skip`/`xfail` yoki coverage
   chegarasini tushirish — qoidabuzarlik.
2. **Secret'lar bilan ishlamaysan.** `.env`ni o'qima, yozma, chiqarma. Yangi sozlama: kodda muhit o'zgaruvchisidan o'qi, `.env.example`ga faqat nomi va soxta qiymat, `docs/SECURITY.md` jadvaliga qator. Ilova majburiy sozlama yo'q bo'lsa darhol to'xtaydi (fail fast).
3. **Haqiqiy shaxsiy ma'lumot ishlatilmaydi.** FIO va Hemis ID testlarda faqat factory/Faker bilan. Haqiqiy talaba ro'yxati, baholar yoki loglar repoga, bulut sessiyasiga va promptga tushmaydi.
4. **Gemini'ga shaxsiy ma'lumot yuborilmaydi** (AI-04): faqat savol, kod va mavzu konteksti. Testlarda AI provayderi doim `fake`.
5. **Talaba kodi hech qachon Django, Celery yoki boshqa servis jarayonida bajarilmaydi** — faqat brauzerda (Pyodide) yoki sandbox konteynerida (AGR-03). Yashirin testlar brauzerga yuborilmaydi.
6. **Avtorizatsiya har endpoint'da obyekt darajasida:** o'qituvchi faqat o'z guruhlarini, talaba faqat o'z ishlarini ko'radi. Har yangi endpoint uchun "begona foydalanuvchi" testi majburiy (IDOR).
7. **Muhim harakatlar audit jurnaliga yoziladi** (ADM-02): rol, baho, parol tiklash, kirish oynasi o'zgarishi.
8. **Yangi texnologiya faqat ADR bilan** (`docs/adr/`), muqobillar solishtirilgandan keyin.
9. **Bitta task — bitta PR.** Istisno (egasining 2026-11-27 qarori): bir-biriga bog'liq 2–3 ta `size:S` issue bitta
   PR'da bo'lishi mumkin — har biri `Closes #` bilan; `size:M` — doim alohida PR. Task bitta sessiyaga sig'masa,
   kod yozishdan oldin subtask'larga bo'l.
10. **Yarim ish qoldirma.** Yangi task faqat oldingisi Definition of Done bo'yicha yopilgandan keyin.
11. **Qaror egasiga tegishli bo'lsa** (talabni o'zgartirish, arxitektura, pul, xavfsizlik, ma'lumot o'chirish) **yoki talab
    noaniq/noto'g'ri bo'lsa** (SRS'dan chetga chiqma, o'zing o'zgartirma): issue'ni `status:blocked` qil, savolni issue va
    `docs/PROGRESS.md`ga yoz, keyingi ready issue'ga o't.

## 6. Definition of Done

- [ ] Avval test yozilgan; unit va integration testlar yashil (real PostgreSQL va Redis bilan).
- [ ] Foydalanuvchi oqimi o'zgargan bo'lsa, Playwright e2e test bor.
- [ ] Lint, type check, gitleaks va `pip-audit`/`npm audit` (high) yashil.
- [ ] Coverage kamida 85% (backend va frontend alohida).
- [ ] Yangi endpoint: ruxsat testi (begona foydalanuvchi 403/404), OpenAPI yangilangan.
- [ ] Migratsiya bo'lsa: `migration-safety` bo'yicha tekshirilgan, orqaga qaytariladigan.
- [ ] Bug tuzatilganda uni takrorlaydigan test qo'shilgan.
- [ ] Interfeys matnlari tarjima faylida, o'zbek tilida.
- [ ] `docs/PROGRESS.md` yangilangan; muhim qaror uchun ADR. `docs/CHANGELOG.md` qo'lda yozilmaydi — PR sarlavhasidan
      (Conventional Commits + talab ID) `scripts/changelog.py` yig'adi (#276).
- [ ] Yangi texnologiya uchun `docs/learn/<texnologiya>.md` darsi.
- [ ] PR tavsifi shablon bo'yicha, bajarilgan talab ID'lari bilan.

## 7. Run, task va skill'lar (tafsilot — havolada)

- Run protokoli (qadamlar, task tanlash, hajm ≥ 4 ball, merge kodlari, yakuniy hujjatlar): `docs/prompts/nightly-run.md`
  ("Run protokoli" bo'limi) — tungi run; `docs/prompts/day-run.md` — kunduzgi; Gemini — `AGENTS.md`.
- Qisqasi: `git pull` → shu fayl va `docs/PROGRESS.md` → sog'liq tekshiruvi (`docs/RECOVERY.md`) → eng kichik
  `status:ready` issue → `claude/<issue-raqami>-<qisqa-nom>` branch → test → kod → PR → `scripts/merge-if-green.sh <PR>`.
- Task holati faqat GitHub Issues label'larida (`status:*`, `type:*`, `size:S|M`, `release:*`, `iter:*`, `agent:*`,
  `effort:*`); talab ID issue sarlavhasida: `[AUTH-02] Login lockout`. Ro'yxat — `nightly-run.md`.
- Skill jadvali (qachon qaysi skill) — `docs/PLAYBOOK.md` 11-bo'lim. Agentlar (`security-reviewer`, `schema-reviewer`,
  `incident-thinker`) faqat auth, sandbox, katta migratsiya va reliz oxirida.

## 8. Qizil chiroq (to'liq tartib: `docs/RECOVERY.md`)

- Har run boshida sog'liq: Yashil / Sariq / Qizil / Infra → `docs/PROGRESS.md`.
- **Sariq:** yangi funksiya olinmaydi, avval tuzatiladi (ko'pi bilan 2 urinish). **Qizil** (kod sabab): to'xta,
  `alert:red-light` issue, **egasining ruxsatini kut**; ortga qaytish faqat PR orqali, tarix o'chirilmaydi.
- **Hech qachon o'zing "Ruxsat" yozma va `approved:*` label qo'yma.** Qizil holatda hech narsa merge qilinmaydi;
  egasi "Ruxsat: X" yozgandan keyin faqat o'sha tiklash PR'i skript orqali merge qilinadi.

## 9. Hisobot

Har run oxirida "📋 Kunlik hisobotlar" (#4) issue'siga bitta izoh, o'zbek tilida (tarkibi — `nightly-run.md`).
Egasi hisobotni o'qiydi, savollarga javob beradi va `needs:owner` PR'larni merge qiladi.
