# ADR-0014: Yopiq kontent — alohida private repo va overlay (AGR-05)

- **Sana:** 2026-12-22
- **Holat:** Qabul qilindi (egasi 2026-12-22 da tasdiqlagan)
- **Reja:** `docs/duet/01-kontentni-ajratish-yoriqnoma.md` (0-bosqich). Format: ADR-0002; baholash: ADR-0007.

## Kontekst

`mlab` public repo. `content/` da 382 fayl javobni oshkor qiladi: yashirin testlar (90), yechimlar (45),
variantlardagi `answer` (225) va mavzu testlari (`quiz.aiken`, 22). API ularni talabaga bermaydi (AGR-05),
lekin talaba ularni GitHub'dan o'qiy oladi. Public Actions loglari ham ochiq: test xatosi yashirin test qismini chiqarishi mumkin.

## Variantlar

| Variant | Afzallik | Kamchilik |
| --- | --- | --- |
| A. **Private repo + overlay** (`MLab-content-private`) | Yangi texnologiya yo'q; kontent PR va CI bilan ko'rib chiqiladi; o'quvchi kod o'zgarmaydi | Ikki repo versiyasini moslash kerak; serverga o'qish kaliti kerak |
| B. git-crypt (shu repoda shifrlangan) | Bitta repo | Kalitni CI, server va har agentga tarqatish kerak; public CI'da ochilsa log ochiq qoladi; kalit oqsa butun tarix ochiladi; fayl nomlari va diff o'lchami ko'rinadi |
| C. Faqat serverda saqlash (repo'siz) | Eng yopiq | Versiya, ko'rib chiqish va CI yo'q (CNT-01 ga zid); server yo'qolsa kontent ham yo'qoladi |
| D. Git submodule | Versiya git'da mahkamlanadi | `labs/<kod>/` ichida ochiq va yopiq fayllar aralash — submodule bunday joylashmaydi, tuzilma va kod o'zgarardi |

## Qaror

**A.** Yopiq repo ildizida `content/` ga nisbatan bir xil yo'llar bo'ladi:

```text
labs/*/tests/hidden/**   labs/*/independent/tests/hidden/**
labs/*/solutions/**      labs/*/independent/solutions/**
labs/*/variants/*.yaml   topics/*/quiz.aiken
labs/*/tutor.yaml        labs/*/independent/tutor.yaml     (ixtiyoriy, AI-10 #728)
```

1. **Overlay** — `scripts/content-private.sh <yopiq repo papkasi>`. Avval yopiq repo tekshiriladi: olti guruhning har biri
   bor (ixtiyoriylari bo'lmasa ham bo'ladi), kutilmagan fayl va symlink yo'q. Keyin `content/` dagi shu yo'llar o'chirilib, qaytadan nusxalanadi. Tekshiruv o'tmasa
   `content/` ga tegilmaydi; takroriy chaqirish bir xil natija beradi.
2. **Public-only rejim** — `MLAB_CONTENT_PUBLIC_ONLY` (default `false`). Yoqilsa `load_labs` yopiq fayllar yo'qligiga ruxsat
   beradi: qadam yashirin testsiz, har darajaga bitta to'ldiruvchi variant (parametr o'rnida uning nomi), `answer` yo'q bo'lsa 0.
   Bor fayllar odatdagidek tekshiriladi, qisman variantlar to'plami — xato. Rejim faqat CI va lokal ishlab chiqish uchun:
   - `config.settings.prod` da yoqilsa ilova ishga tushmaydi (fail fast);
   - `config.settings.test` da doim o'chiq — natija muhitga bog'liq emas; repodagi `content/` ni o'qiydigan test rejimni
     `public_only_content` fixture'i bilan o'zi yoqadi. Shuning uchun public CI fayllar bor paytda ham, o'chirilgach ham yashil;
   - `check_lab_solutions` uni hisobga olmaydi — har doim to'liq kontent talab qiladi.
3. **Tekshiruvlar joyi.** Yopiq kontentni o'qiydigan tekshiruvlar faqat yopiq repo CI'sida (`content-ci`): `check_lab_solutions`
   launcher orqali, real kontent testlari va `labs-content` e2e. U public `mlab` ni **tokensiz** klon qiladi. Public CI'ga yopiq
   repo tokeni **berilmaydi**. `skip`/`xfail` ishlatilmaydi: testlar yopiq repoga ko'chgan.
4. **Qo'riqchi** — `scripts/check-public-content.sh`: git kuzatayotgan fayllarda yopiq yo'l, `quiz.aiken`, `ANSWER:` qatori yoki
   variantda `answer` kaliti bo'lsa xato. Faqat fayl nomlarini chiqaradi.
5. **Tarix qayta yozilmaydi.** Eski fayllar public tarixda qoladi va oshkor bo'lgan deb hisoblanadi; tarixni tozalash nusxa va
   forklarni qaytarmaydi, `good-*` teglarini buzadi. O'rniga kontentning o'zi yangilanadi.

### Ko'chirilgan testlar

| Eski joyi (public) | Yopiq repoda |
| --- | --- |
| `backend/tests/grading/test_agr_07_course_labs.py` | `tests/backend/` (o'sha nom) |
| `backend/tests/grading/test_agr_07_independent_a06_a10.py` | `tests/backend/` (o'sha nom) |
| `backend/tests/grading/test_agr_07_independent_a11_a15.py` | `tests/backend/` (o'sha nom) |
| `test_int_02_understanding.py::test_int_02_repo_content_every_variant_has_questions` | `tests/backend/test_repo_content_import.py` |
| `frontend/e2e/labs-content.spec.ts` | `tests/e2e/` (o'sha nom) |

Uchta test (`test_cnt_01_repo_content_imports`, `test_agr_07_every_course_lab_is_reachable_from_its_topic`,
`test_agr_07_course_labs_each_on_own_topic`) va `ai_mode` testi public'da qoldi (public-only rejimda); dastlabki ikkitasining
to'liq rejimdagi varianti yopiq repoda. `check_lab_solutions` qadami public `ci.yml` dan PR-2 da olinadi.

## Oqibatlar

- **PR-1 (shu qaror):** skriptlar, rejim, testlar ko'chishi. 382 fayl va workflow'lar o'zgarmaydi, qo'riqchi hali `ci` ga ulanmagan.
- **PR-2 (`needs:owner`):** fayllar `git rm`, `.gitignore`, `content/PRIVATE_REF` (yopiq repo SHA'si), `deploy/deploy.sh` overlay
  qadami, `ci.yml` (qo'riqchi qo'shiladi, `check_lab_solutions` olinadi), `CLAUDE.md`/`AGENTS.md`.
- **PR-1 va PR-2 orasida** yopiq fayllar ikki joyda turadi, manba — yopiq repo. PR-2 dan oldin public nusxa yopiq repo bilan
  solishtiriladi, shu orada public'da o'zgargan fayl yo'qolmasin.
- **Kontent formati o'zgarsa** ikkala repoda birga PR kerak; `scripts/check-private.sh <mlab ref>` PR branch'ini merge'dan oldin tekshiradi.
- **2026-12-22 — billing yo'q: Actions o'rniga sessiya tekshiruvi.** Private repoda GitHub-hosted Actions ishlamaydi, `content-ci` faqat
  qo'lda ishga tushadigan holda qoldirildi. Uning o'rniga yopiq repodagi `scripts/check-private.sh` ni Claude sessiyasi yoki kompyuter
  yuritadi: `content/`, baholash, sandbox yoki kontent yuklovchisi o'zgargan PR'da merge'dan oldin va haftada bir marta to'liq
  (`docs/prompts/nightly-run.md`, "Yopiq kontent tekshiruvi"). Kamchiligi: qoidani GitHub majburlamaydi, uni sessiya bajaradi.
- **Lokal ishlab chiqish:** yopiq repoga kirish bo'lsa overlay, bo'lmasa `MLAB_CONTENT_PUBLIC_ONLY=1` (lab ochiladi, lekin
  baho faqat ko'rinadigan testlardan). Keyin overlay bilan qayta import to'ldiruvchilarni almashtiradi.
- **Qoldiq xavf:** serverdagi yopiq repo kalitini shu serverdagi self-hosted runner job'lari o'qiy olishi mumkin (audit J2) —
  kalit qo'yishdan oldin egasi yopadi.
