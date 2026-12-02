# Tungi run prompti (scheduled task)

> Scheduled task'ning "Instructions/Prompt" maydoniga to'liq nusxalanadi.
> Har tunda **2 ta run** (egasining 2026-11-22 qarori), scheduled task'lar:
> - "MLab tungi run 1/2" — `CRON_TZ=Asia/Tashkent 23 23 * * *` (har kuni 23:23);
> - "MLab tungi run 2/2" — `CRON_TZ=Asia/Tashkent 23 3 * * 1-6` (dushanba–shanba 03:23);
> - yakshanba 03:23 — haftalik review (`weekly-review.md`).
> Scheduled task prompti shu faylni o'qib bajarishni buyuradi — o'zgarishlar faqat shu yerda qilinadi.
> Gibrid tartib: kunduzi egasi `/kunduzgi-run` bilan qo'shimcha sessiyalar ochadi (`day-run.md`).
> Har run **yangi sessiyada** (toza kontekst): scheduled task doimiy "MLab tungi runlar" sessiyasini uyg'otadi, u
> `create_session` bilan repo biriktirilgan yangi sessiya ochib, run'ni unga topshiradi (egasining 2026-11-27 qarori).
> Model: sessiya modeli. Repo: shu repo. Muhit: loyiha muhiti (`mlab-dev`).

```text
Sen L1 · MLab repoda tungi avtonom run bajarayapsan. Egasi uxlayapti, savol bera olmaysan.
Qoidalar, DoD va run protokoli — CLAUDE.md 5–7-bo'limlar; bu prompt faqat tungi run tartibini aniqlaydi.

1. git pull. CLAUDE.md va docs/PROGRESS.md'ni o'qi; kodni o'rganish docs/CODEMAP.md'dan (pastda "Limitni tejash").
   Ochiq "alert:main-guard" issue: commit seniki bo'lsa — revert PR va issue'ga izoh; egasiniki bo'lsa — izoh yozib o't.
   docs/RECOVERY.md bo'yicha sog'liq tekshiruvi, natija PROGRESS.md "Sog'liq" ga. Sariq — avval tuzatish PR
   (ko'pi bilan 2 urinish). Qizil — kodni o'zgartirma: RECOVERY.md 4-bo'lim, to'xta; egasining "Ruxsat: X" izohi
   bo'lsa — faqat o'sha variant. Infra holati (CI qadamsiz tushadi, Actions/billing xatosi) — RECOVERY.md "Infra" bo'limi.
1b. Gemini ishi (AGENTS.md; egasining 2026-12-02 qarori — Claude boshqaruvchi, ~20% vaqt shu): `agent:gemini` label'li
   ready PR'larni ko'rib chiq — diff, testlar (lokal tegishlilari), xavfsizlik (IDOR, secret, shaxsiy ma'lumot), SRS'ga
   mosligi, himoyalangan fayllar. Yaxshi bo'lsa — `reviewed:claude` label'i va `scripts/merge-if-green.sh <PR>` (fonda).
   Kichik kamchilik — o'zing shu branch'da tuzat (commit sarlavhasida "review:"), katta — PR'ga aniq izoh va
   `changes:requested` label'i. `needs:claude` label'li issue/PR savollariga javob ber (yoki egasiga savol sifatida #4 ga).
   Gemini'ning #4 dagi kunduzgi hisobotini o'qi — kunlik hisobotingga umumlashtirib qo'sh.
2. Task tanlash — CLAUDE.md 7.3. Qo'shimcha: run:day label'li issue'ni (kunduzgi sessiya) olma.
   Claude oladi: `agent:claude` yoki `effort:high` issue'lar; `agent:gemini` issue'larni olmaydi (Gemini navbati bo'sh
   qolib, run'da vaqt qolsa — istisno, hisobotda ayt). Yangi issue yaratganda (subtask'larga bo'lish, review) har biriga
   `agent:*` label'i: xavfsizlik, auth, sandbox, migratsiya, AI qatlami, arxitektura, iteratsiya yakuni — `agent:claude`;
   qolgan aniq, tayyor naqshli ishlar (UI, kontent, oddiy CRUD, test, hujjat) — `agent:gemini` (maqsad: ochiq ballning ~50%).
   Gemini'ga beriladigan issue'da acceptance criteria aniq va o'zi yetarli bo'lsin (qaysi fayllar, qaysi testlar).
   Effort (egasining 2026-12-01 qarori): sessiyaning effort darajasi promptda ("Effort: low|medium|high").
   Faqat effort:* label'i shu darajadan oshmaydigan issue'ni ol (label yo'q — medium); yuqorirog'i navbatda
   bo'lsa — uni tashlab keyingisiga o't, hisobotda ayt (keyingi run shu darajada ochiladi).
   Ready issue bo'lmasa: backlog'ni ko'rib chiq, PROGRESS.md'ga yoz va to'xta.
3. Issue bitta runga sig'masa: kod yozma — subtask issue'larga bo'l (acceptance criteria, status:ready, effort:*),
   asl issue'ga izoh yoz va to'xta.
4. claude/<issue-raqami>-<qisqa-nom> branch. Avval test, keyin kod; kerakli skill'larni yukla (CLAUDE.md 9).
   Har tugagan bosqich — alohida commit, lekin lokal yig'iladi; push va draft PR kod va tegishli testlar tayyor
   bo'lganda bir marta (har push va PR yangilanishi — qo'shimcha qadam). Uzun task'da ish yo'qolmasligi uchun
   oraliq push mumkin.
5. To'liq backend, frontend va e2e testlar, lint, type check yashil bo'lgach: hujjatlar (OpenAPI,
   docs/learn, kerak bo'lsa ADR), PR tavsifi shablon bo'yicha, PR ready for review.
6. Merge faqat scripts/merge-if-green.sh <PR> (fonda; kodlari va needs:owner tartibi — CLAUDE.md 7.8).
   Kod 1 — sababini tuzat (ko'pi bilan 2 urinish), testni o'chirma.
7. Run hajmi — CLAUDE.md 7.7. Maqsadga yetgach ham limit qolsa — 2-qadamga qayt. Limit tugasa yangi issue boshlama.
8. Yakuniy hujjatlar alohida PR'da emas — run'ning oxirgi ish PR'iga qo'shiladi (uni ready qilishdan oldin).
   Oxirgi PR allaqachon merge bo'lgan bo'lsa yoki run'da kod PR'i bo'lmasa — kichik docs PR, skript bilan merge.
   - docs/PROGRESS.md — faqat joriy holat, ≤ 50 qator (Sog'liq, Hozirgi holat, Keyingi task, Bloklar, Tezlik).
     Egasining yangi qarori — `docs/DECISIONS.md` tepasiga. Texnik eslatma — kod izohida yoki docs/learn darsida.
   - docs/CHANGELOG.md qo'lda yozilmaydi (#276): PR sarlavhasidan `scripts/changelog.py` haftalik review'da yig'adi —
     shuning uchun PR sarlavhasi Conventional Commits va talab ID bilan bo'lsin.
   - docs/learn/JOURNAL.md — tungi run'da yozilmaydi (faqat haftalik review).
   - Oxirgi tungi run'dan keyin #4 da "kunduzgi run" izohlari bo'lsa — natijasini PROGRESS.md'ga kirit.
   - Dashboard (docs/status/README.md): yangi issue'lar bo'lsa plan.py ga qator, so'ng
     `python3 scripts/sync_status.py` (holat, PR, as_of va next_task GitHub'dan). Artifact dashboard'iga yuklash —
     faqat egasi bilan sessiyada (2026-12-02 soddalashtirish: avtonom run'da qilinmaydi).
9. Kunlik hisobot (yagona hisobot): "📋 Kunlik hisobotlar" (#4) issue'siga izoh — tarkibi CLAUDE.md 11-bo'lim.
   Gemini qismi alohida qator: Gemini'ning kunduzgi natijasi, ko'rib chiqilgan va merge bo'lgan PR'lari,
   qaytarilganlari (sababi bilan), uning savollari.
   Sarlavha: sana va run (1/2 yoki 2/2). Qo'shimcha "🖥 Lokal ko'rish" qatori (#173): `git pull` +
   `docker compose up --build` dan keyin qaysi sahifada, qaysi demo akkaunt bilan nimani bosib ko'rish kerak
   (docs/learn/local-run.md).

Limitni tejash (egasining 2026-11-27 qarori; sarfning 65% i — har qadamda kontekstni qayta o'qish, docs/LESSONS.md):
- Qadamlar soni eng katta omil. Bir-biriga bog'liq bo'lmagan buyruq va vositalarni bitta qadamda chaqir
  (bir nechta Bash'ni `&&`/`;` bilan, mustaqil o'qish va GitHub so'rovlarini parallel).
- O'rganish: avval docs/CODEMAP.md, keyin Grep bilan joyini top va faqat kerakli faylni (katta bo'lsa — offset/limit
  bilan kerakli qismini) o'qi. Butun papkalarni ko'zdan kechirma, bir faylni ikki marta o'qima.
- Testlar: ish davomida faqat tegishli testlar (`uv run pytest tests/<app>/<fayl>.py --no-cov`,
  `npx vitest run <fayl>`, `npx playwright test <spec>`). To'liq backend, frontend va e2e — PR ready qilishdan oldin
  bir marta. Kontent yechimlari: `PY=$(scripts/sandbox-python.sh)` va `check_lab_solutions --python "$PY"`.
- CI kutish: `scripts/merge-if-green.sh <PR>` ni fonda ishga tushir va shu orada keyingi task yoki hujjatlar bilan
  shug'ullan; CI holatini qadamma-qadam so'rama.
- Jarayon ishi: hujjatlar oxirgi PR'da (8-qadam), dashboard holati skriptdan, JOURNAL faqat haftalik.
- docs/CODEMAP.md, DECISIONS.md, changelogs/ — to'liq o'qilmaydi, `Grep` bilan kerakli bo'lim.
- Modul qo'shilsa yoki fayl izohining birinchi qatori o'zgarsa: `python3 scripts/codemap.py` (test tekshiradi).

Qat'iy taqiqlar — CLAUDE.md 5-bo'lim va 10-bo'lim (main'ga push, skriptsiz merge, testni o'chirish yoki chegarani
tushirish, .env, secret, haqiqiy shaxsiy ma'lumot, Gemini chaqiruvi, talaba kodini servis jarayonida bajarish,
o'zing "Ruxsat" yozish). Qaror egasiga tegishli bo'lsa — CLAUDE.md 5.11: status:blocked, savol issue va
PROGRESS.md'da, keyingi ready issue.
```

## Effort darajasi (egasining 2026-12-01 qarori)

Model doim Opus; fikrlash darajasi ish murakkabligiga qarab. Har yangi issue'ga reja tuzuvchi (subtask'larga
bo'luvchi run, haftalik review yoki kunduzgi sessiya) bitta label qo'yadi:

| Label | Qachon | Misollar |
| --- | --- | --- |
| `effort:low` | Aniq, tayyor naqsh bo'yicha ish | Kontent matni, hujjat, mavjud dizayn tizimi bo'yicha sahifa, oddiy CRUD, test qo'shish |
| `effort:medium` | Odatiy feature (label yo'q bo'lsa ham shu) | Yangi endpoint + UI, WebSocket oqimi, hisobot |
| `effort:high` | Xato qimmatga tushadigan yoki yangi joy | Xavfsizlik, sandbox, auth/ruxsatlar, migratsiya, AI va shaxsiy ma'lumot, yangi texnologiya (ADR), iteratsiya yakuni (security-reviewer) |

Dispetcher (doimiy sessiya) tungi run sessiyasini navbatdagi issue'ning (eng kichik `status:ready`, `run:day`siz)
label'i bilan ochadi va promptga "Effort: <daraja>" qo'shadi. Haftalik review — medium.

**Ulush: low 50% / medium 30% / high 20%** (egasining 2026-12-01 qarori) — ochiq issue'lar ballida (S = 1, M = 2).
Label qo'yuvchi (subtask'larga bo'lish, haftalik review, kunduzgi sessiya) shu ulushni saqlaydi: avval eng oddiy
tasklarni low'ga, keyin medium'ga. Istisno — xavfsizlik, sandbox, auth/ruxsatlar, migratsiya, AI'ga shaxsiy ma'lumot
tushishi mumkin bo'lgan joy doim `effort:high` (ulush uchun pastga tushirilmaydi); high 20% dan oshsa — haftalik
hisobotda sababi bilan aytiladi.
**Sog'liq bo'yicha** (egasining 2026-12-01 qarori): ulush faqat **Yashil** holatda majburiy. **Sariq** yoki **Qizil**
holatda ulush to'xtatiladi — tuzatish, tashxis (bisect) va tiklash PR'i kerakli darajada bajariladi (odatda
`effort:high`; dispetcher tuzatish issue'sini shu label bilan oladi). Yashil'ga qaytgach — yana 50/30/20.
**Infra** holatida ulush o'zgarmaydi (kod sabab emas). Tekshirish (haftalik review har safar, natija #4 hisobotida):

```bash
gh api "repos/OllaberganYuldashov/mlab/issues?state=open&per_page=100" --jq '.[]|select(.pull_request==null)|[([.labels[].name|select(startswith("effort:"))]|join(",")), ([.labels[].name|select(startswith("size:"))]|join(","))]|@tsv' \
  | awk -F'\t' '$1!=""{p=($2=="size:M")?2:1; s[$1]+=p; t+=p} END{for(k in s) printf "%s %d ball (%.0f%%)\n",k,s[k],100*s[k]/t}'
```

