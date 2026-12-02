# PROGRESS — L1 · MLab holati

> Faqat joriy holat (docs/prompts/nightly-run.md, 8-qadam): Sog'liq, Hozirgi holat, Keyingi task, Bloklar,
> Egasining qarorlari, Tezlik. "Oxirgi tugagan tasklar" — faqat oxirgi 3 run. Tarix — `docs/CHANGELOG.md`,
> `docs/learn/JOURNAL.md` (eski yozuvlar "Arxiv" bo'limida) va "📋 Kunlik hisobotlar" (#4).

## Sog'liq
- Holat: **Yashil** (2026-12-01, tungi run 2/2): main CI yashil (`known-good` 870c427), ochiq `alert:*` yo'q. To'liq backend 1123 passed (96,9%), frontend 218 (93,2%), e2e 69.
- Oxirgi yashil nuqta: `good-2026-11-29-1119-6b142e6` (main `6b142e6`)
- Tuzatish urinishlari: 0
- Ochiq `alert:main-guard` / `alert:red-light`: yo'q
- Actions sarfi: repo public — bepul. 1-dekabrdan private: `scripts/actions-usage.sh` (CI-BUDGET PR egasi push qilishini kutmoqda).

## Hozirgi holat
- Reliz: **R1 — MVP, I3** (I1 va I2 yopildi 2026-11-24 — `docs/iterations/I1.md`, `I2.md`) (R0 kodi yopildi 2026-11-23; serverga bog'liq qism — birinchi deploy, smoke, tiklash sinovi — server tayyor bo'lganda)
- Oxirgi tugagan tasklar: tungi run 2/2 (1-dekabr tuni): #255 → PR #260 (stlite A15 da, LAB-08), #256 → PR #259 (Caddy `/stlite/` keshi, `needs:owner`). Tungi run 1/2 (1-dekabr, kechki): #226 + #227 → PR #252, PR #253 (cross-spawn audit), #244 → PR #257 (UI-01 mock-up), #254 → ADR-0008. Tungi run 2/2 (30-noyabr → 1-dekabr tuni): #222 → PR #241, #223 → PR #242, #225 → PR #243.

## Keyingi task
- I4: keyingi **#228** (AI provayder qatlami, M, **effort:high** — keyingi run high darajada ochilsin); so'ng #229–#231 (hammasi #228 ga bog'liq), #233 (I4 yakuni, high). LAB-08 (stlite) tayyor; PR #259 (Caddy keshi) egasini kutmoqda. Monitoring (MON-01..07) va chat (COM-01..03) tayyor.
- UI: UI-01 tanlandi (yorug' — A, qorong'i — C); navbat: #245 (tokenlar) → #262 (dark rejim), #246, #247 → #248 (yakun, ikkala rejim).
- I3: qoldi **#167** (I3 yakuni) va #214 (CI sandbox job, `needs:owner`) — #203 (PR #210, `needs:owner`) merge bo'lgach. Uchidan-uchiga sinov uchun Docker kerak (bulut sessiyasida Docker daemon yo'q).
- #166 (eski, #202/#203 ga bo'lingan) — yopish kerak (bu sessiyada issue yopishga ruxsat berilmadi).
- Egasini kutmoqda: PR #210 (`deploy/`), PR #259 (`deploy/Caddyfile`, `/stlite/` keshi), CI daqiqalarini tejash o'zgarishlari (`claude/ci-minutes`, lokal stash; egasi `!` buyrug'i bilan push qiladi).
- #108 da `deploy/Caddyfile` CSP (`'wasm-unsafe-eval'`) va `/pyodide/` keshi — alohida `needs:owner` PR bo'ladi.
- R0: faqat serverga bog'liq qism ochiq (birinchi deploy, smoke, tiklash sinovi — `docs/learn/server.md`).

## Bloklar (egasining javobi kerak)
- Gemini PR'larini merge qilish uchun `merge-gate.yml`, `main-guard.yml`, `merge-if-green.sh` ga `gemini/` ruxsati va
  `reviewed:claude` sharti kerak — himoyalangan fayllar, Claude o'zgartira olmaydi; patch egasida (PR tavsifida).
- #213 — CI tejash o'zgarishlari (`claude/ci-minutes`) 1-dekabrgacha push qilinishi kerak: repo private bo'lgach Actions daqiqalari yana tugashi mumkin (tavsiya A).
- #211 — runner qoldiq xavfi (talaba kodi bilan bir interpretatordagi hook'lar): A (aniqlash + INT-04 belgisi, tavsiya) yoki B (testlar faqat ma'lumot bilan, R2/R3).
- #34 — main-guard yolg'on signali: tuzatish kodi #34 izohida; `main-guard.yml` Claude uchun taqiqlangan —
  egasi veb-muharrirda qo'llaydi va issue'ni yopadi.
- Server, domen va HTTPS — server boshqa lokal tarmoqdan ko'chirilmoqda (muddati noma'lum). Deploy shu
  tayyor bo'lgach (R1 orasida); HSTS `includeSubDomains`/preload ham domenga bog'liq.
- Sertifikatda universitet logotipidan foydalanish ruxsati (I5 gacha).
- Setup skript: sessiya boshida PostgreSQL/Redis ishlamayotgan bo'lishi mumkin — har run boshida
  `service postgresql start && service redis-server start` (yangilangan skript `docs/prompts/setup-script.sh`).

## Egasining qarorlari (2026-12-02, sessiyada)
- **Claude + Gemini (Antigravity):** Claude — boshqaruvchi (rejalash, arxitektura, xavfsizlik, `effort:high`, tungi
  run'lar, Gemini PR'larini ko'rib chiqish va merge, egasiga hisobot); Gemini — ijrochi (`agent:gemini`, oson va o'rta
  ishlar, kunduzgi avtopilot run'lar, hisobot #4 orqali Claude'ga). Ulush: ~50% Gemini, ~30% Claude, ~20% Claude review.
  Muloqot — GitHub. Branch'lar: `claude/...` va `gemini/...`. Haftalik: Gemini ham mustaqil ko'rik va baho yozadi.
  Jarayon — maksimal sodda: hujjatlash bor, mukammallik emas; ustuvorlik — tezroq bitirish, xavfsizlik, tezlik.
  Qoidalar: `AGENTS.md`, promptlar `docs/prompts/gemini-*.md`. 1-qadam: Gemini arxitektura ko'rigi (`gemini-architecture-review.md`).
- **UI-01: A** — yorug' rejim A (sokin akademik); **qorong'i rejim ham bo'ladi — C ("IDE") palitrasi**, foydalanuvchi
  tanlaydi (tizim / yorug' / qorong'i). Yangi task #262 (UI-02b, M); #245 tokenlari ikkala rejimga, #248 ikkala rejimni tekshiradi.

## Egasining qarorlari (2026-12-01, sessiyada)
- **UI dizayn — "A":** I4 dan keyin, I5 dan oldin alohida "UI" mini-iteratsiyasi (#244–#248, ~8 ball). Avval
  UI-01: 3 ta mock-up, egasi tanlaydi; keyin dizayn tizimi, laboratoriya va jonli panel, qolgan sahifalar, WCAG AA.
- **Model va effort:** Sonnet emas — doim Opus 5.5, fikrlash darajasi ish murakkabligiga qarab (`effort:low|medium|high`
  label'lari; dispetcher tungi run'ni navbatdagi issue darajasida ochadi). Qoidalar: `docs/prompts/nightly-run.md`.
  Ulush: **low 50% / medium 30% / high 20%** (ochiq issue'lar ballida); xavfsizlik, sandbox, auth, migratsiya,
  AI'ga shaxsiy ma'lumot — doim high. 2026-12-01 holati: 50 / 31 / 19 %.
  Ulush faqat Yashil holatda; Sariq/Qizil'da tuzatish kerakli darajada (odatda high), keyin yana 50/30/20.

## Egasining qarorlari (2026-11-27, sessiyada)
- INT-02: noto'g'ri javobda ball **yarmiga** kamayadi (100 → 50, 40 → 20) — PR #195.
- #193: "Ruxsat: A" — Actions tiklandi (repo vaqtincha public; 1-dekabrda yana private).
- GitHub'ga pul to'lanmaydi; bepul limitdan samarali foydalanish — sifat va tezlik pasaymasligi shart (docs/CI-BUDGET.md).
- Har doim o'zbek tilida javob berish.
- Ish tartibi — **gibrid ("C")**: kechasi avtomatik tungi run'lar (har biri yangi sessiyada), kunduzi egasi haftalik
  limit sarfiga qarab 0–2 ta `/kunduzgi-run` sessiyasini boshqaradi (`docs/prompts/day-run.md`; `run:day` label'i).
  Maqsad: MVP kodi ~7–9-dekabr.

## Egasining qarorlari (2026-11-23, sessiyada)
- #38 (Hemis ID tasdiqlash): MVP uchun **A** — hozirgi oqim (o'qituvchi I1 da a'zolikni tasdiqlaydi, nizoda admin
  tuzatadi); **R3 da B** — ro'yxat + bir martalik faollashtirish kodi (#41).
- Deploy: R0 dan keyin server tayyor bo'lishini **kutmasdan R1 ga o'tiladi**. R0-15 (Dockerfile, compose.prod,
  Caddyfile) serversiz qilinadi va tekshiriladi; R0-16 dan serverga bog'liq qism (birinchi deploy, haqiqiy
  smoke test, zaxira sinovi) server tayyor bo'lganda R1 orasida bajariladi. R0 shu qism bilan ochiq qoladi.
- Monobloklar (NFR-02 sinov profili): Intel Core i5 10–12-avlod, **8 GB RAM**, Windows 10/11, **Chrome**.
  I2 dagi Pyodide laboratoriyasi shu profilda sinaladi: xotira byudjeti (brauzer tabi ~1–1,5 GB),
  paketlar soni va yuklanish vaqti shunga qarab tanlanadi; Playwright e2e — Chromium.
- Rozilik matni (SRS 7-bo'lim, Claude taklifi) **yurist tomonidan ma'qullandi** — SRS 12-bo'limdagi bu ochiq
  savol yopildi; matn o'zgarmaydi (`PRIVACY_POLICY_VERSION = 2026-11-22`).
- #34: egasi hammasi avtomatlashgan bo'lishini xohlaydi; main-guard tuzatishi egasi tomonidan qo'llanadi
  (himoyalangan fayl). Claude main-guard ogohlantirishlarini o'zi yopmaydi.

## Egasining qarorlari (2026-11-21/22, sessiyada)
- Lockout kaliti — Hemis ID + IP (#11 izohi).
- Hemis ID — 12 xonali, faqat raqam (#8 izohi).
- INT-02: tushunish savollari R1 da variantga bog'liq, oldindan tayyorlangan (I3).
- Merge (2026-11-22, "B"): oddiy PR'larni Claude `merge-if-green.sh` bilan merge qiladi; `needs:owner` PR'larni egasi.
  ("A" — hamma merge Claude'da — rad etildi: auto-mode xavfsizlik tekshiruvi o'z-o'zini merge qilishni bloklagan.)
- Run'lar: har tunda 2 ta (23:23 har kuni, 03:23 dush–shan; yakshanba 03:23 — haftalik review). Hajm: ≥ 2 M yoki 4 S.
- Egasi kunlik hisobotni o'qiydi, savollarga javob beradi va `needs:owner` PR'larni merge qiladi.
- Scheduled task'lar "MLab tungi runlar" sessiyasiga (session_016ErEP48sYh335V6WwbWk5T) xabar yuboradi:
  connector'siz trigger yangi sessiyada repo'ga kira olmaydi, shuning uchun doimiy sessiya ishlatiladi.

## Tezlik va MVP prognozi
> Har yakshanba haftalik review to'ldiradi (`docs/prompts/weekly-review.md` 5b). Ball: M = 2, S = 1.

| Hafta | Yopilgan ball | Runlar | Qoldiq (taxmin) | MVP prognozi |
| --- | --- | --- | --- | --- |
| 2026-11-22 (boshlang'ich) | 4 (R0-01, R0-02) | 1 interaktiv | ~394 (R0 24 + R1 kodi 240 + kontent 130) | 8–10 hafta (2027 yanvar oxiri – fevral boshi) |
| 2026-11-29 | 129 (77 issue; 23–24-noyabr 95, 25–29-noyabr ~23) | ~31 (tungi 13 + kunduzgi/custom 18) | ~110 (R0 server ~6, I3 qoldig'i ~5, I4 ~45, I5 ~45, kontent ~10) — qayta baholandi | 2026-12-14 … 2026-12-27 (oxirgi 5 kun tezligi ~30–60 ball/hafta) |
