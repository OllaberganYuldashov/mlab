# MLab: natija paketi gibridi bo’yicha Claude Code uchun yo’riqnoma

Dec 22, 2026 · @Ollabergan

Bu yo’riqnoma “Brauzerda tekshirish va yechimlarni himoyalash” rejasining 1–3-bosqichlari uchun. Avval 0-bosqich (yopiq kontent) tugagan bo’lishi kerak, chunki kutilgan qiymatlar yopiq yechimlardan hisoblanadi. Ijrochi — Claude Code, merge — egasi. 8-bo’limda har PR uchun tayyor promptlar bor.

## 1. Maqsad

- **Topshirish navbatsiz bo’ladi.** Talaba kodi brauzerda (Pyodide) bajariladi, serverga kod va kichik natija paketi boradi, server uni kutilgan qiymatlar bilan solishtirib, ballni darhol qaytaradi. Serverda talaba kodi bajarilmaydi.
- **Yakuniy ishonch sandbox’da qoladi.** Docker sandbox har urinishda emas, tanlab va fonda ishlaydi: yakuniy urinish, nazorat rejimi, shubhali urinishlar va tasodifiy namuna.
- **Raqam almashish ishlamaydi.** Har talabaga alohida parametrlar va yashirin kirishlar (challenge) beriladi.
- **Yechim brauzerga bormaydi.** Kutilgan qiymatlar faqat bazada, talaba API’si ularni hech qachon qaytarmaydi.

## 2. Hozirgi kod bo’yicha asos (`main` 63fbbdc)

- `frontend/src/lab/checker.ts` — brauzerda ko’rinadigan testlar; natija shakli `{status, error, stdout, tests: [{step, name, passed, message, ms}]}`.
- `apps/grading/worker.py` — `build_payload` → `get_sandbox().run` → `_valid_result` → `compute_score` (`results.step_breakdown`) → jarima, tushunish savollari (INT-02), XP, monitoring. Natija `Submission.result` da runner shaklida.
- `apps/grading/variants.py` — variant HMAC bilan tanlanadi; `StudentAssignment.seed` (`dataset_seed`) hisoblanadi, lekin baholashda hali ishlatilmaydi.
- `apps/grading/solutions.py` — har variant uchun yechimni runner orqali bajarish allaqachon bor (kutilgan qiymatlarni hisoblash shu yerga suyanadi).
- 90 yashirin testning tahlili: ko’pchiligi `ns` dagi nomlangan qiymatlarni (son, massiv, DataFrame, lug’at, satr) etalon bilan solishtiradi. Alohida turlar: model obyekti (`model`, `knn`, `svm_rbf` — xossalari va `predict`), chaqiriladigan funksiya (`predict_one`), grafik (`ax`, `fig`, `axes` — chiziqlar soni, belgilar, legend), xulosa matni (`conclusion`), vaqt o’lchovlari (`*_time`, `speedup`), saqlangan model (`blob`, `restored`), Streamlit kodi (`app_code`).

## 3. Arxitektura

### 3.1 Uch qism

1. **Extractor (ochiq).** Bitta Python moduli: `sandbox/mlab_outputs.py`. U talaba nomlar fazosidan (`ns`) topshiriqda e’lon qilingan chiqishlarni oladi va JSON’ga o’giradi. Aynan bir fayl brauzerda (Pyodide), sandbox’da va CI’da ishlaydi. Yechim yoki kutilgan qiymat unda yo’q.
2. **Kutilgan qiymatlar (yopiq).** Yechim sandbox’da bajariladi va xuddi shu extractor bilan chiqishlari olinadi. Natija `ExpectedOutput` jadvalida, faqat serverda.
3. **Solishtirgich (server).** `apps/grading/instant.py`: sof Python, `eval` yo’q, talaba kodi yo’q. Natijani hozirgi runner shaklida qaytaradi (`tests` ichida `kind: "hidden"`, `name: "output:<kalit>"`). Shunda `compute_score`, `step_breakdown`, natija sahifasi va o’qituvchi paneli o’zgarmaydi.

### 3.2 `assignment.yaml` va `independent/task.yaml` ga yangi bo’lim

```yaml
instant: true            # topshiriq darhol baholanadimi (default false)
steps:
  - key: evaluate
    title: "R² va MSE"
    points: 40
    verify: instant      # instant | sandbox (default: instant, agar outputs bo'lsa)
    outputs:
      - {key: r2,  type: number, rtol: 1.0e-6}
      - {key: mse, type: number, rtol: 1.0e-6}
  - key: fit
    outputs:
      - {key: model, type: model, attrs: [coef_, intercept_], rtol: 1.0e-6}
      - {key: model, type: predict, on: challenge}      # 3-bosqichdan
  - key: plot
    verify: sandbox      # grafik: darhol taxminiy, rasmiy — sandbox
    outputs:
      - {key: ax, type: figure}
```

### 3.3 Chiqish turlari

| Tur | Extractor nima oladi | Solishtirgich qanday tekshiradi |
| --- | --- | --- |
| `number` | `float`, NaN/inf belgisi bilan | `math.isclose` (`rtol`, `atol`) |
| `int`, `bool`, `str` | Qiymatning o’zi | Aniq tenglik (`str` uchun bo’sh joy va registr qoidasi spec’da) |
| `array` | shape, dtype turi, qiymatlar (cheklangan hajm) | shape teng, `allclose` |
| `frame` | ustunlar, indeks, qiymatlar (`to_dict("split")`) | ustunlar to’plami va qiymatlar `allclose` |
| `dict`, `list` | Rekursiv, ichidagi turlar bilan | Rekursiv |
| `model` | Sklearn obyekt sinfi nomi va `attrs` dagi xossalar | Sinf nomi + xossalar `allclose` |
| `predict` | `ns[key].predict(X)` yoki `ns[key](row)` yashirin kirishlarda | Bashoratlar mosligi (klassifikatsiyada ulush, regressiyada `allclose`) |
| `figure` | Axes soni, chiziqlar va ularning nuqtalar soni, o’q belgilari bo’sh emasligi, legend borligi | Spec’dagi shartlar; rasmiy ball sandbox’da |
| `text` | Satr uzunligi va bo’sh emasligi | Hozirgi yashirin test bilan bir xil shart |
| `timing` | Son | Faqat musbat va mantiqiy oraliqda (aniq qiymat solishtirilmaydi) |
| `sandbox` | Hech narsa | Qadam faqat sandbox’da baholanadi |

Cheklovlar: paket JSON’i 256 KB dan oshmaydi, massiv elementlari soni chegaralangan, chuqurlik ≤ 6. Noto’g’ri tur yoki hajm — shu chiqish “o’tmadi”, butun so’rov 400 emas.

### 3.4 Ma’lumotlar modeli

- `AssignmentStep.outputs` (JSON) va `AssignmentStep.verify` (`instant` | `sandbox`); `Assignment.instant` (bool).
- Yangi `ExpectedOutput`: `assignment`, `kind` (lab/independent), `variant` (FK, null) yoki `student_assignment` (FK, null, 3-bosqich), `values` (JSON), `content_version`, `status` (`pending` | `ready` | `error`), `computed_at`. Unikal cheklovlar: variant bo’yicha va talaba topshirig’i bo’yicha.
- `Submission`: `mode` (`instant` | `sandbox`), `outputs` (JSON, talabadan kelgan xom paket), `verification` (`none` | `pending` | `verified` | `mismatch` | `error`), `verification_result` (JSON), `verified_at`.
- Rasmiy ball qoidasi: tasdiqlangan bo’lsa — sandbox balli; tasdiqlanmagan bo’lsa — darhol berilgan ball. Farq bo’lsa — `mismatch`, ball sandbox’niki, o’zgarish audit jurnaliga (ADM-02), `code_flags` ga belgi.
- Migratsiyalar `migration-safety` bo’yicha: yangi ustunlar default bilan, orqaga qaytariladigan.

### 3.5 API

- `POST /api/labs/{kod}/submissions` (va `independent`): `{code, outputs?, client?: {pyodide, ms}}`. `outputs` bo’lsa va topshiriq `instant` bo’lsa — javob darhol `status: done` va ball bilan; aks holda hozirgidek navbat.
- Javobga `mode` va `verification` maydonlari; `docs/openapi.yaml` va `frontend/src/api/schema.d.ts` yangilanadi.
- Talaba endpoint’larida `ExpectedOutput.values` hech qachon yo’q (avtomatik test). Begona foydalanuvchi testi (IDOR) har yangi endpoint uchun.
- Darhol baholashga alohida throttle: topshiriq bo’yicha soatiga cheklov (masalan, 30), urinishlar soni o’qituvchiga ko’rinadi.

### 3.6 Frontend

- “Topshirish” bosilganda: worker’da talaba kodi + `mlab_outputs.extract(ns, spec, challenge)` bajariladi → paket → POST. Kod brauzerda xato bersa ham paket yuboriladi (status bilan), server qaror qiladi.
- Natija: ball darhol; “Tasdiqlanmagan” / “Tasdiqlangan” / “Qayta tekshirildi” belgisi; `sandbox` qadamlar “Tekshirilmoqda”.
- `mlab_outputs.py` frontend’ga build vaqtida bitta manbadan nusxalanadi (masalan, `prebuild` skripti), qo’lda nusxa yo’q.
- Matnlar `uz.json` da; Playwright e2e: darhol ball, tasdiqlash belgisi, xato holati.

### 3.7 Sandbox tomoni

- Runner’ga yangi rejim: `mode: "extract"` — kodni bajaradi va testlar o’rniga extractor natijasini qaytaradi. Shu rejim kutilgan qiymatlarni hisoblashda ishlatiladi.
- Tasdiqlash — hozirgi to’liq rejim (ko’rinadigan va yashirin testlar), o’zgarishsiz.

## 4. Tanlab tasdiqlash (2-bosqich)

Sandbox quyidagi holatlarda ishlaydi, past ustuvorlikdagi alohida Celery navbatida:

1. **Yakuniy urinish.** Kirish oynasi yopilganda (`sections/windows`) har talabaning eng yaxshi rasmiy urinishi.
2. **Nazorat rejimi.** Nazorat (proctored) rejimidagi barcha urinishlar — darhol baholash o’chadi, hozirgi oqim ishlaydi.
3. **Shubhali urinish.** Brauzerda kod xato bergan, lekin paket to’g’ri; paket to’g’ri, lekin kodda kerakli nom yo’q; `code_flags` bor; urinishlar orasidagi vaqt g’ayritabiiy qisqa.
4. **Tasodifiy namuna.** Ehtimol guruh sozlamasida (default 15%); tanlov `HMAC(VARIANT_SECRET, submission_id)` bilan, talaba oldindan bila olmaydi.
5. **O’qituvchi tugmasi.** “Qayta tekshirish” (audit bilan).

Iliq konteynerlar:

- **Avval o’lchash.** Launcher va runner loglariga: konteyner starti, import, talaba kodi, testlar vaqti alohida (#662).
- **Keyin iliq havza.** Launcher oldindan 1–2 konteyner ko’taradi: runner bola jarayonni oldindan yaratadi, bola numpy/pandas/sklearn’ni import qilib, kodni kutadi. So’rov kelganda payload shu konteynerga yoziladi; ishdan keyin konteyner o’chiriladi va yangisi isitiladi. Har urinish baribir yangi konteynerda. Konteyner sozlamalari (tarmoqsiz, read-only, 512 MB, pids) o’zgarmaydi. `deploy/` va launcher o’zgarishi — `needs:owner`.

XP (ADR-0013): darhol berilgan ball uchun XP yoziladi; tasdiqlashda ball tushsa, ledger’ga tuzatuvchi yozuv. Claude Code ADR-0013 ga mos yo’lni tanlaydi.

## 5. Alohida parametrlar va yashirin kirishlar (3-bosqich)

- **Parametrlar.** Variant fayliga `per_student` bo’limi: qaysi parametrlar talaba `seed` idan hosil qilinadi (masalan, `seed: int 0..9999`, `test_size: [0.2, 0.25, 0.3]`, `features` ro’yxatidan tanlov). Hosil qilingan parametrlar `StudentAssignment.params` da saqlanadi va shartda ko’rsatiladi.
- **Challenge.** Talaba topshirig’i yaratilganda server maxfiy seed bilan 30–50 qatorlik belgilar jadvalini yaratadi (datasetdagi qatorlarga shovqin qo’shib yoki diapazon ichida sintetik). Bu qatorlar datasetda yo’q, shuning uchun to’g’ri javobni qidirib topib bo’lmaydi. Kutilgan javob — etalon modelning shu qatorlardagi bashorati.
- **Hisoblash.** `StudentAssignment` yaratilganda fonda sandbox vazifasi: yechim + extractor talaba parametrlari va challenge bilan → `ExpectedOutput(student_assignment=...)`. Tayyor bo’lmaguncha shu talaba uchun topshirish hozirgi sandbox oqimida ishlaydi. Hajm: 30 talaba × 15 lab ≈ 450 ishga tushirish, semestr davomida.
- **Imzo shart emas.** Challenge serverda talaba topshirig’iga bog’lab saqlanadi, brauzer faqat uning qatorlarini oladi. Boshqa talabaning paketini yuborish foyda bermaydi.

## 6. PR’lar va tartib

> **2026-12-22 qarori (#721):** tartib o’zgardi — avval 2b (vaqt o’lchovlari va iliq konteynerlar, #727), keyin alohida
> parametrlar (3), oxirida darhol baholash (0, 1a–1c, 2a). ADR raqamlari: 0015 — darhol baholash, 0016 — mastery, 0017 — arena.

Har PR uchun avval GitHub issue (`type:`, `size:M`, `release:`, talab ID), `claude/<issue>-<nom>` branch, CLAUDE.md 6-bo’limdagi Definition of Done.

| PR | Mazmuni | Himoyalangan fayl | Bog’liqlik |
| --- | --- | --- | --- |
| 0 | `docs/SRS.md` da AGR-02/AGR-05 ni yangilash (egasi 2026-12-22 da natija paketi gibridini tanladi); `docs/adr/0015-instant-grading.md` | SRS — ha | 0-bosqich |
| 1a | Backend: model va migratsiya, `mlab_outputs.py`, runner `extract` rejimi, `instant.py`, `compute_expected` vazifasi va buyruq, API, throttle, testlar | Yo’q | PR 0 |
| 1b | Frontend: paket yig’ish, natija belgilari, e2e; A04 va A09 da `instant: true` (pilot) | Yo’q | 1a |
| 1c | Kontent: barcha lablarga `outputs` (yopiq repoda kutilgan qiymatlar tekshiruvi bilan) | Yo’q | 1b |
| 2a | Tanlab tasdiqlash, `verification`, o’qituvchi paneli, XP tuzatish | Yo’q | 1c |
| 2b | Vaqt o’lchovlari va iliq konteynerlar | `deploy/`, launcher — ha | 2a |
| 3 | `per_student` parametrlar, challenge, talaba bo’yicha kutilgan qiymatlar | Yo’q | 2a |

## 7. Qabul mezonlari

- **Tenglik (paritet).** Barcha lab va variantlar uchun: namunaviy yechim darhol baholashda ham, sandbox’da ham 100 ball; `wrong.py` ikkalasida ham kamida bitta qadamdan yiqiladi. Bu yopiq repo CI’sida avtomatik.
- **Tezlik.** Darhol topshirishning server javobi p95 < 300 ms (Locust bilan, haqiqiy sandbox’siz).
- **Sizib chiqmaslik.** Talaba rolidagi har endpoint javobida `ExpectedOutput.values`, yechim yoki yashirin test matni yo’q (test bor).
- **Chidamlilik.** Noto’g’ri paketlar (juda katta, NaN, chuqur, noto’g’ri tur, boshqa talabaning challenge’i) 500 bermaydi, faqat “o’tmadi” (fuzz test).
- **Tasdiqlash.** Nomuvofiqlikda ball sandbox’niki, audit yozuvi va o’qituvchi panelida belgi bor.
- **Zaxira.** `instant: false` yoki kutilgan qiymat tayyor bo’lmasa, oqim hozirgidek ishlaydi.
- CI yashil, coverage ≥ 85%, `skip`/`xfail` yo’q.

## 8. Claude Code uchun promptlar

Avval umumiy promptni, keyin navbatdagi PR promptini yuboring. Har PR merge bo’lgach keyingisiga o’ting.

### 8.1 Umumiy kontekst (har sessiya boshida)

```text
Loyiha: MLab (L1). Avval CLAUDE.md, docs/PLAYBOOK.md, docs/ARCHITECTURE.md, docs/adr/0006, 0007, 0013 va
"MLab: natija paketi gibridi bo'yicha Claude Code uchun yo'riqnoma" ni o'qi (egasi matnini beradi).
Maqsad: topshirishni navbatsiz qilish. Talaba kodi brauzerda bajariladi, serverga kod va natija paketi
boradi, server kutilgan qiymatlar bilan solishtiradi. Sandbox faqat tanlab tasdiqlaydi.
Qat'iy: talaba kodi serverda faqat sandbox'da; kutilgan qiymatlar, yechimlar va yashirin testlar
brauzerga va talaba API'siga hech qachon chiqmaydi; CLAUDE.md qoidalari (claude/ branch, PR, test oldin,
coverage >= 85%, skip/xfail yo'q, secret'lar bilan ishlamaysan). PR'larni merge qilmaysan.
Yopiq kontent (yashirin testlar, yechimlar) alohida private repoda: kerak bo'lsa ikkala repo ulangan
bo'lishi kerak; yopiq kontent bilan ishlaydigan tekshiruvlar faqat yopiq repo CI'sida.
Har PR oxirida qisqa hisobot: nima qilindi, CI holati, mendan nima kerak.
```

### 8.2 PR 0: SRS va ADR

```text
PR 0. Egasi 2026-12-22 da "natija paketi gibridi"ni tanladi. docs/adr/0015-instant-grading.md yoz:
kontekst (har urinishda konteyner, 2 slot, navbat), variantlar (hozirgi; to'liq brauzer bahosi;
natija paketi + tanlab tasdiqlash; iliq konteynerlar yolg'iz), qaror (yo'riqnomaning 3-5-bo'limlari),
oqibatlar va qoldiq xavflar. docs/SRS.md da AGR-02 va AGR-05 ni shu qarorga moslab yangila,
yangi talablar ID'lari bilan (AGR-11 darhol baholash, AGR-12 tanlab tasdiqlash). SRS himoyalangan:
needs:owner, tavsifda "Nega himoyalangan fayl o'zgardi".
```

### 8.3 PR 1a: backend

```text
PR 1a (backend). Yo'riqnomaning 3.1-3.5 va 3.7-bo'limlari bo'yicha:
1. sandbox/mlab_outputs.py: extract(ns, spec, challenge=None) -> dict. Turlar: number, int, bool, str,
   array, frame, dict, list, model, predict, figure, text, timing, sandbox. Faqat standart kutubxona +
   numpy/pandas (bo'lsa). Hajm cheklovlari. To'liq unit testlar (CPython'da).
2. sandbox/runner.py: mode "extract" - kodni hozirgi kabi bola jarayonda bajaradi, testlar o'rniga
   extract natijasini qaytaradi. Mavjud himoyalar (nonce, toza builtins, byudjet) saqlanadi. Testlar.
3. Model: Assignment.instant, AssignmentStep.outputs/verify, ExpectedOutput, Submission.mode/outputs/
   verification/verification_result/verified_at. Migratsiyalar migration-safety bo'yicha.
4. Kontent importi: outputs va verify maydonlarini o'qish va validatsiya (noto'g'ri tur - ContentError).
5. apps/grading/expected.py + Celery vazifasi + manage.py compute_expected_outputs: har variant uchun
   yechimni extract rejimida sandbox'da bajarib, ExpectedOutput yozadi (idempotent, content_version).
6. apps/grading/instant.py: compare(spec, outputs, expected) -> runner shaklidagi result
   (kind "hidden", name "output:<kalit>", xabar umumiy). eval yo'q. Fuzz testlar.
7. API: POST submissions ga ixtiyoriy outputs; instant bo'lsa darhol done va ball, aks holda navbat.
   Throttle. Javobda mode va verification. OpenAPI va schema.d.ts. IDOR testlari.
   Talaba endpoint'larida ExpectedOutput yo'qligini tekshiruvchi test.
8. Pilot uchun A04 assignment.yaml ga outputs qo'sh (instant: false qoladi, 1b da yoqiladi).
9. Yopiq repo CI'siga paritet testi: har variant uchun yechim darhol rejimda 100, wrong.py yiqiladi.
```

### 8.4 PR 1b: frontend

```text
PR 1b (frontend). Yo'riqnomaning 3.6-bo'limi bo'yicha:
1. mlab_outputs.py ni prebuild bosqichida sandbox/ dan bitta manbadan frontend'ga olish (qo'lda nusxa yo'q).
2. SubmitPanel: topshirishda worker'da kod + extract, paketni POST qilish. Brauzer xatosi bo'lsa ham
   paket status bilan yuboriladi. Vaqt chegarasi checker.ts dagi kabi.
3. Natija: darhol ball, "Tasdiqlanmagan / Tasdiqlangan / Qayta tekshirildi" belgisi, sandbox qadamlar
   "Tekshirilmoqda". Matnlar uz.json da. Vitest va Playwright e2e (darhol ball, xato, zaxira oqim).
4. A04 va A09 da instant: true (pilot). Boshqa lablar o'zgarmaydi.
```

### 8.5 PR 1c: kontent

```text
PR 1c (kontent). Har lab va mustaqil topshiriq qadamiga outputs yoz: yashirin test nimani tekshirsa,
outputs xuddi shuni qamrab olsin (yo'riqnoma 2 va 3.3-bo'limlari). Grafik, xulosa va Streamlit
qadamlari verify: sandbox. Har labni yopiq repo CI'sidagi paritet testi bilan tekshir, keyin instant: true.
Qamrab olinmagan yashirin test shartlarini ro'yxat qilib PR tavsifiga yoz.
```

### 8.6 PR 2a va 2b: tasdiqlash va iliq konteynerlar

```text
PR 2a. Yo'riqnomaning 4-bo'limi: past ustuvorlikdagi verify navbati; sabablar: yakuniy urinish (oyna
yopilganda), nazorat rejimi (darhol baholash o'chadi), shubhali urinish, tasodifiy namuna
(HMAC(VARIANT_SECRET, submission_id), guruh sozlamasi, default 15%), o'qituvchi tugmasi. Nomuvofiqlikda
ball sandbox'niki, audit yozuvi, code_flags belgisi, o'qituvchi panelida ko'rinish. XP tuzatishi
ADR-0013 bo'yicha. Testlar.

PR 2b (needs:owner). Avval launcher va runner'ga vaqt o'lchovlari (start, import, kod, testlar).
Keyin iliq havza: runner bola jarayonni oldindan yaratib kutubxonalarni import qiladi; launcher 1-2
konteynerni oldindan ko'taradi; har so'rov yangi konteynerda, ishdan keyin o'chiriladi va yangisi
isitiladi. Konteyner cheklovlari o'zgarmaydi. Hujum testlari (sandbox/tests) yashil. RAM byudjetini
ARCHITECTURE.md bo'yicha tekshir va o'lchovlarni docs/loadtest ga yoz.
```

### 8.7 PR 3: alohida parametrlar va challenge

```text
PR 3. Yo'riqnomaning 5-bo'limi: variantlarda per_student bo'limi, parametrlar StudentAssignment.seed
dan deterministik hosil qilinadi va saqlanadi; challenge qatorlari maxfiy seed bilan yaratiladi
(datasetda yo'q qatorlar), talaba topshirig'iga bog'lab saqlanadi; ExpectedOutput talaba bo'yicha
fonda hisoblanadi, tayyor bo'lmaguncha sandbox oqimi. predict turidagi outputs challenge bilan ishlaydi.
Boshqa talabaning challenge'i yoki paketi foyda bermasligini test bilan isbotla.
```
