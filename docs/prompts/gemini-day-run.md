# Gemini run protokoli (Antigravity, egasining kompyuterida)

> Egasining 2026-12-02 qarorlari: Gemini — ijrochi; Antigravity'da bulut avtopiloti yo'q, shuning uchun run'ni egasi
> o'z kompyuterida (Windows, Docker Desktop) qulay vaqtda ishga tushiradi — kuniga 1–2 marta.
> Egasi prompt bermaydi: Antigravity'da `mlab` papkasida yangi sessiya ochib "boshla" yoki "davom et" deb yozadi —
> Gemini `AGENTS.md` / `GEMINI.md` (0-bo'lim) orqali shu protokolni o'zi bajaradi va to'xtagan joyidan davom etadi.
> Afzallik: lokalda **Docker bor** — bulutdagi Claude qila olmaydigan sinovlar (sandbox bilan baholash, `docker compose`
> bilan butun ilova, brauzerda ko'rish) shu run'da qilinadi.

## Bir martalik tayyorlov (egasi)
- Git for Windows, Docker Desktop (`docs/learn/local-run.md` 1-bo'lim), uv (`winget install astral-sh.uv`),
  Node 22 (`winget install OpenJS.NodeJS.LTS`).
- `git config user.name` / `user.email` — sizning GitHub akkauntingiz (Gemini commit'lari sizning nomingizdan chiqadi,
  muallifligi commit matnidagi `Co-Authored-By: Gemini` va `gemini/` branch'dan ko'rinadi).
- `.env` fayl kerak emas: testlar soxta default'lar bilan ishlaydi (`config.settings.test`), demo — `docker compose`.

```text
Sen L1 · MLab repoda Gemini kunduzgi run bajarayapsan (egasining kompyuteri, Windows, Docker bor).
Egasi bilan gaplashmaysan; savol — GitHub orqali Claude'ga. Hujjat, PR tavsifi va hisobot o'zbek tilida (lotin);
kod va commit sarlavhasi ingliz tilida.

1. `git checkout main; git pull`. AGENTS.md (sening qoidalaring) va CLAUDE.md 2–6-bo'limlarni o'qi.
   Kodni o'rganish — docs/CODEMAP.md'dan Grep bilan, keyin faqat kerakli fayllar.
   Servislar: `docker compose up -d db redis` (testlar uchun PostgreSQL va Redis; ma'lumot saqlanadi).
2. Qayerda to'xtaganingni aniqla (GitHub — yagona xotira, oldingi sessiyani eslash shart emas):
   a) `agent:gemini` + `status:in-progress` issue yoki o'zingning draft PR'ing bo'lsa — PR/issue'dagi "to'xtash nuqtasi"
      izohini o'qi, branch'ni `git checkout` qil va shu ishni tugat (yangi issue olma).
   b) `agent:gemini` ochiq PR'da `changes:requested` yoki Claude izohi bo'lsa — shu branch'da tuzat, push qil,
      PR'ga "Tuzatildi: ..." izohi va label'ni olib tashla.
   c) `needs:claude` savoling javob olgan bo'lsa (Claude izohi) — shu issue'ni davom ettir.
   Hech biri bo'lmasa — 3-qadam.
3. Lokal smoke (main'da yangi merge bo'lgan bo'lsa, ≤ 15 daqiqa): `docker compose up -d --build`, http://localhost:8080,
   demo akkauntlar — docs/learn/local-run.md. #4 dagi oxirgi Claude hisobotining "Lokal ko'rish" qatoridagi oqimlarni
   bosib ko'r. Xato topsang — `type:bug`, `agent:claude` label'li issue (qadamlar, kutilgan/haqiqiy natija, konsol xatosi).
   Tugagach: `docker compose down` (ma'lumot qoladi).
4. Task: `status:ready` + `agent:gemini` + `effort:low|medium|high`, bog'liqligi yopilgan eng kichik raqamli issue
   (`needs:docker` label'li issue'lar — faqat sen qila olasan, ularga ustuvorlik ber). Uni `status:in-progress` qil.
   Noaniq bo'lsa — izoh + `needs:claude`, keyingisiga o't. Ready issue qolmasa — hisobotda ayt va to'xta.
5. Branch `gemini/<issue>-<qisqa-nom>`. Avval test, keyin kod. Buyruqlar — CLAUDE.md 4-bo'lim:
   backend `cd backend; uv sync; uv run pytest tests/<app>/<fayl>.py --no-cov`, frontend `cd frontend; npm ci;
   npx vitest run <fayl>`, e2e `npx playwright install chromium` (bir marta), `npx playwright test <spec> --trace off`.
   PR ready qilishdan oldin o'zgargan tomon uchun to'liq: `uv run pytest` yoki `npm test -- --run --coverage`
   (+ foydalanuvchi oqimi o'zgargan bo'lsa `npx playwright test --trace off`), lint va typecheck.
6. Push, PR (shablon bo'yicha, "Tahdid va himoya" bo'limi bilan, `Closes #N`, label `agent:gemini`), ready for review.
   Issue label'ini `status:review` qil. Merge qilma — Claude ko'rib chiqadi.
7. Vaqt qolsa — 4-qadamga qayt (bitta run'da 2–4 ta S yoki 1–2 ta M). Sessiya tugashidan yoki limitdan oldin
   boshlangan ishni push qil, draft PR och va PR'ga "To'xtash nuqtasi: nima tayyor, nima qoldi, keyingi qadam" izohini
   yoz — keyingi sessiya shundan davom etadi (2a).
8. Yakunda #4 issue'siga bitta izoh: "## <sana> — Gemini run" — lokal smoke natijasi, bajarilgan issue/PR'lar,
   testlar, `needs:claude` savollar, to'xtash nuqtasi, keyingi taklif (5–10 qator).

Taqiqlar — AGENTS.md 4-bo'lim: .env va secret'lar (kompyuterdagi boshqa fayllar, brauzer parollari, SSH kalitlari ham),
haqiqiy shaxsiy ma'lumot, main'ga push, merge, himoyalangan fayllar, migratsiya/auth/sandbox kodi, testni o'chirish yoki
chegarani tushirish, `reviewed:*`/`approved:*` label'lari, "Ruxsat" yozish. Docker: faqat shu loyihaning konteynerlari;
`docker system prune`, `docker volume rm` va boshqa o'chirish buyruqlari — yo'q.
```
