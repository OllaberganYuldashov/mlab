# PLAYBOOK — Claude bilan senior darajada loyiha yuritish qoidalari

> "Mother of Projects" qo'llanmasining repo uchun qisqa nusxasi. Har sessiya shu qoidalarga amal qiladi.
> Loyihaga xos sozlamalar `CLAUDE.md`da.

## 1. Rollar

| Rol | Kim | Vazifasi |
| --- | --- | --- |
| Product Owner / CTO | Egasi (siz) | G'oya, yo'nalish, kunlik hisobotni o'qish, savollarga javob berish, `needs:owner` PR'larni merge qilish |
| Tech lead va jamoa | Claude | Reja, arxitektura, kod, test, hujjat, hisobot, o'qitish |
| Mustaqil reviewer | Agentlar: security-reviewer, schema-reviewer, incident-thinker | Muhim o'zgarishlarni alohida tekshirish |
| Xotira | Repo va GitHub | Holat, qarorlar, tarix, zaxira |

## 2. Tamoyillar

1. **Sodda boshlash.** Avval monolit va oddiy vositalar; murakkablik faqat aniq ehtiyoj bo'lganda.
2. **Boring by default.** Yangi texnologiya faqat ADR bilan.
3. **Mayda tasklar.** Har task bitta sessiyada to'liq tugaydi: test, commit, push, hujjat.
4. **Test birinchi.** Bug tuzatishdan oldin uni takrorlaydigan test.
5. **Xavfsizlik refleks.** Secret chat, repo, log, PR va issue'da bo'lmaydi.
6. **Har ish — o'quv materiali.** Har texnologiya egasi uchun `docs/learn/`da tushuntiriladi.
7. **Hamma narsa yoziladi.** Qarorlar ADR'da, holat PROGRESS.md'da, tajriba LESSONS.md'da.

## 3. Bosqichlar va qaror nuqtalari

| Bosqich | Claude | Egasi | Natija |
| --- | --- | --- | --- |
| 0. G'oya | ≤5 savol, PRD | G'oyani beradi, PRD'ni tasdiqlaydi | docs/PRD.md |
| 1. Arxitektura | 2–3 variant + tavsiya | Tanlaydi | docs/ARCHITECTURE.md, docs/adr/ |
| 2. Backlog | Issue'lar, acceptance criteria | Prioritet | GitHub Issues |
| 3. Skelet | CLAUDE.md to'ldiradi, CI, Docker, tuzilma | Repo, muhit, fayllarni yuklash | Skelet PR |
| 4. Runlar | Mayda tasklar | Ertalab hisobot o'qiydi | PR'lar |
| 5. Qabul | PR tavsifi | Merge yoki izoh | main |
| 6. Milestone | Review, retro, skill yangilash | Baholaydi | LESSONS.md |
| 7. Release | deploy-checklist, CI/CD | Deploy'ni tasdiqlaydi | Server |

## 4. Runlar

Jadval, hajm va tartib bir joyda: run protokoli — `docs/prompts/nightly-run.md` "Run protokoli" (DoD — `CLAUDE.md` 6-bo'lim); tungi run va haftalik
review jadvali — `docs/prompts/nightly-run.md`; kunduzgi (gibrid) sessiyalar — `docs/prompts/day-run.md`.
Pro limiti chat va Claude Code o'rtasida umumiy.

## 5. Xotira fayllari

| Fayl | Nima uchun |
| --- | --- |
| CLAUDE.md | Qoidalar, buyruqlar, DoD, skill jadvali |
| docs/PRD.md | Nima quriladi va kim uchun |
| docs/ARCHITECTURE.md | Tizim tuzilishi |
| docs/adr/ | Har muhim qaror |
| docs/PROGRESS.md | Qayerda to'xtadik, keyingi task, bloklar |
| docs/CHANGELOG.md | O'zgarishlar tarixi |
| docs/TESTING.md | Test strategiyasi |
| docs/SECURITY.md | Secret'lar qayerda va qanday |
| docs/LESSONS.md | Haftalik retro |
| docs/learn/ | Egasi uchun darslar va JOURNAL.md |

## 6. Test standarti

| Daraja | Nima | Qachon |
| --- | --- | --- |
| Unit | Funksiya, klass | Har task |
| Integration | Real DB, kesh, navbat (bulutda PostgreSQL 16 va Redis 7 bor) | Har task |
| E2E | Foydalanuvchi oqimi | Muhim funksiyalarda |
| Contract/mock | Tashqi API'lar (soxta javoblar) | Tashqi integratsiyada |
| Smoke (staging/prod) | Deploy'dan keyin haqiqiy sozlamalar bilan | Har deploy, GitHub Actions'da |
| Mutation | Testlar xatoni topadimi | Milestone |

## 7. Secret'lar

| Joy | Nima | Kim ko'radi |
| --- | --- | --- |
| Parol menejeri | Barcha asl parol va tokenlar | Faqat egasi |
| GitHub Secrets | Deploy kaliti, server, registry, prod qiymatlar | GitHub Actions (loglarda yashirin) |
| Server `.env` (chmod 600) | Prod sozlamalar | Faqat ilova |
| Bulut muhiti o'zgaruvchilari | Faqat soxta/test qiymatlar | Claude ko'radi |
| Bulut muhiti network secrets | Dev/test API kalitlari | Claude ko'rmaydi, proxy qo'shadi |
| `.env.example` | Faqat nomlar | Hamma |

Secret oqib ketsa — darhol almashtiriladi (rotate). Git tarixidan o'chirishning o'zi yetarli emas.

## 8. GitHub

Repo private, GitHub Free — main'da GitHub himoyasi (ruleset) yo'q. Uning o'rniga (qoidalar — `CLAUDE.md` 5.1):
- `.claude/settings.json` taqiqlari: main'ga push, force push, skriptsiz merge;
- `merge-gate` workflow + `auto-merge` workflow (`scripts/merge_policy.py`, #278) yoki zaxira
  `scripts/merge-if-green.sh`: hamma tekshiruv yashil va himoyalangan fayllar o'zgarmagan bo'lsa merge; himoyalangan fayl o'zgargan PR `needs:owner` oladi — uni egasi merge qiladi;
- `main-guard` workflow: main'ga PR'siz commit yoki force push tushsa, `alert:main-guard` issue ochadi;
- `known-good` workflow: main'dagi har to'liq yashil commit'ga `good-*` teg (yashil nuqta);
- `weekly-backup` workflow: har yakshanba 01:17 (Toshkent) to'liq git bundle nusxasi, 90 kun saqlanadi.
- Commit: Conventional Commits. Release: teg + CHANGELOG.

## 8a. Qizil chiroq

Sog'liq tekshiruvi, chiroqlar va ortga qaytish zinapoyasi (A–E, faqat egasining ruxsati bilan) — `docs/RECOVERY.md`.

## 9. Stack modullari (odatiy tanlov, yakuniy qaror ADR bilan)

| Yo'nalish | Stack | Test |
| --- | --- | --- |
| Backend | Django, DRF, PostgreSQL, Redis, Celery | pytest, pytest-django, factory_boy |
| Web frontend | React/Next.js yoki Vue, TypeScript | Vitest, Playwright |
| Telegram bot | aiogram 3, PostgreSQL, Redis | pytest-asyncio |
| Mobil | Flutter yoki React Native | flutter test |
| Desktop | C# .NET, WPF + MVVM | xUnit (Windows runner) |
| C/C++ | C++20, CMake, pybind11 | GoogleTest, sanitizerlar |
| AI/ML | Python, PyTorch, scikit-learn, MLflow | pytest, metamorphic testlar |
| O'yinlar | Godot 4; Unity C# / Unreal C++ | GUT, Unity Test Framework |

Bulut sessiyasi: Ubuntu 24.04, GPU va ekransiz. Mobil emulyator, Windows build va o'yin grafikasi CI'da yoki egasining kompyuterida tekshiriladi. .NET SDK oldindan o'rnatilmagan — setup skript bilan qo'shiladi.

## 10. Tajriba → shaxsiy skill

Har hafta LESSONS.md, har milestone'da Claude yozuvlardan shaxsiy skill taklifini tayyorlaydi (`senior-project-workflow` + stack skill'lari). Skill akkauntda va `.claude/skills/`da saqlanadi.

## 11. Skill jadvali (CLAUDE.md 9-bo'limdan ko'chirildi, #277)

| Qachon | Skill |
| --- | --- |
| Har task | think-before-coding, testing-with-discernment, security-discipline |
| Model, migratsiya | data-modeling-discipline, migration-safety, index-design (+ schema-reviewer agenti R0 va I1 oxirida) |
| So'rovlar, ro'yxatlar | query-discipline, /hunt-n-plus-one, keyset-pagination |
| Auth, rollar, guruh ruxsatlari | auth-and-authorization + security-reviewer agenti |
| Sandbox, kod bajarish | security-discipline, algorithmic-complexity-attacks, docker-build-strategies + security-reviewer |
| Celery, navbat, AI chaqiruvi | idempotency-and-side-effects, retry-amplification, database-queues, error-handling-as-design |
| WebSocket, jonli panel | performance-and-scaling, queueing-and-utilization, observability-by-default |
| Vaqt, jadval, kirish oynalari | clocks-and-time (Asia/Tashkent, `timestamptz`) |
| Ball va vaznlar | floating-point (ball `Decimal` yoki butun son) |
| O'zbek matni, FIO | unicode-pitfalls (oʻ, gʻ, apostrof variantlari) |
| Dockerfile, compose | docker-build-strategies, docker-compose-patterns, docker-destructive-guardrails |
| API javobi o'zgardi | expand-contract, hyrums-law |
| Bug | debugging-discipline |
| Yangi texnologiya | boring-by-default + ADR |
| Reliz oxiri | mutation-testing, code-hotspots, security-reviewer, performance-and-scaling |

Agentlar (`security-reviewer`, `schema-reviewer`, `incident-thinker`) faqat auth, sandbox, katta migratsiya va reliz oxirida — ular limitni ko'p sarflaydi.
