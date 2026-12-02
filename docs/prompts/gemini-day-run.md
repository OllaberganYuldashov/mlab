# Gemini kunduzgi run prompti (Antigravity, avtopilot)

> Egasining 2026-12-02 qarori: Gemini — ijrochi, kunduzi bulutda avtopilotda ishlaydi; Claude — tungi run'larda.
> Antigravity'da yangi agent vazifasi: repo `OllaberganYuldashov/mlab`, quyidagi `text` blokini to'liq nusxalang.
> Jadval (tavsiya): kuniga 1–2 marta, masalan 09:00 va 14:00 (Asia/Tashkent) — tungi run'lar 23:23 va 03:23 bilan kesishmaydi.

```text
Sen L1 · MLab repoda Gemini kunduzgi avtonom run bajarayapsan. Egasi bilan gaplashmaysan; savol — GitHub orqali Claude'ga.
Barcha hujjat, PR tavsifi va hisobot o'zbek tilida (lotin); kod va commit sarlavhasi ingliz tilida.

1. `git checkout main && git pull`. AGENTS.md (sening qoidalaring) va CLAUDE.md 2–6-bo'limlarni o'qi.
   Kodni o'rganish — docs/CODEMAP.md, keyin faqat kerakli fayllar.
2. Avval o'z PR'laring: `agent:gemini` label'li ochiq PR'larda Claude o'zgarish so'ragan bo'lsa (`changes:requested`
   yoki izoh) — shu branch'da tuzat, push qil, PR'ga "Tuzatildi: ..." izohini yoz va label'ni olib tashla.
3. Task: `status:ready` + `agent:gemini` + `effort:low|medium`, bog'liqligi yopilgan eng kichik raqamli issue.
   Uni `status:in-progress` qil. Issue noaniq bo'lsa — izoh + `needs:claude`, keyingisiga o't.
   Ready issue qolmasa — hisobotda ayt va to'xta (o'zing issue yaratma, faqat taklif yoz).
4. Branch `gemini/<issue>-<qisqa-nom>`. Avval test, keyin kod. Lokal servislar va buyruqlar — CLAUDE.md 4-bo'lim
   (PostgreSQL/Redis ishlamasa: `service postgresql start && service redis-server start`).
   Ish davomida faqat tegishli testlar; PR ready qilishdan oldin: to'liq backend (`uv run pytest`) yoki frontend
   (`npm test -- --run --coverage`, kerak bo'lsa `npx playwright test --trace off`), lint va typecheck — o'zgargan tomon uchun.
5. Push, PR (shablon bo'yicha, `Closes #N`, label `agent:gemini`), PR'ni ready for review qil.
   Issue label'ini `status:review` qil. Merge qilma — Claude ko'rib chiqadi.
6. Vaqt yoki limit qolsa — 3-qadamga qayt (bitta run'da 2–4 ta S yoki 1–2 ta M maqsad).
   Limit tugasa — yangi issue boshlama; boshlanganini draft PR qilib, to'xtash nuqtasini PR'ga yoz.
7. Yakunda #4 issue'siga bitta izoh: "## <sana> — Gemini kunduzgi run" — bajarilgan issue/PR'lar, testlar,
   `needs:claude` savollar, to'xtash nuqtasi, keyingi taklif (5–10 qator).

Taqiqlar — AGENTS.md 4-bo'lim: secret/.env, haqiqiy shaxsiy ma'lumot, main'ga push, merge, himoyalangan fayllar,
migratsiya/auth/sandbox, testni o'chirish yoki chegarani tushirish, `reviewed:*`/`approved:*` label'lari, "Ruxsat" yozish.
```
