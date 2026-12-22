# Gemini API va almashtiriladigan AI qatlami (I4-12, #228)

> Talablar: AI-04 (server proksisi, shaxsiy ma'lumot yo'q), AI-07 (almashtiriladigan provayder).
> Kod: `backend/apps/tutor/` — `providers.py`, `privacy.py`, `prompts.py`, `views.py`.

## 1. Nima uchun server proksisi

Brauzer Gemini'ga to'g'ridan-to'g'ri murojaat qilsa, API kaliti sahifa kodida ko'rinadi va har kim uni
o'z maqsadida ishlatadi (pul va kvota). Shuning uchun oqim:

```text
Brauzer ──POST /api/labs/M05/tutor {question, code}──▶ Django ──generateContent──▶ Gemini
        ◀──────────── {answer} ─────────────────────────       ◀── javob ──
```

Kalit faqat serverdagi `.env` da (`GEMINI_API_KEY`) va so'rovning `x-goog-api-key` sarlavhasida —
URL'da emas (URL'lar proksi va xato loglariga tushadi).

## 2. Almashtiriladigan qatlam (AI-07)

`Provider` — bitta metodli interfeys: `answer(TutorPrompt) -> str` (JSON matni, 5-bo'lim).

| Implementatsiya | Qayerda | Nima qiladi |
| --- | --- | --- |
| `FakeProvider` | testlar, bulut sessiyasi, lokal | tarmoqqa chiqmaydi, so'rovni `calls` ga yozadi |
| `GeminiProvider` | prod | Gemini REST API, standart `urllib` (yangi kutubxona yo'q) |

Tanlov — `AI_PROVIDER` muhit o'zgaruvchisi. Fail fast: `gemini` kalitsiz ishga tushmaydi, prod'da `fake`
taqiqlangan (talabaga soxta javob ketmasin). R4 da pullik model — faqat yangi klass, view o'zgarmaydi.

## 3. Shaxsiy ma'lumot (AI-04)

`TutorPrompt` da faqat `system`, `question`, `code`, `topic`, `check` va `history` bor — FIO yoki Hemis ID uchun joy yo'q.
Talaba ularni savolga yoki kod izohiga o'zi yozsa ham `privacy.redact` almashtiradi: o'z FIO qismlari
(butun so'z, pastki chiziq ham chegara), o'z Hemis ID'si (bo'sh joy yoki chiziqcha bilan ham), har qanday
email → `[ism]`, `[id]`, `[email]`. Testda (`tests/tutor/test_ai_04_proxy.py`) provayderga ketgan matnda
bular yo'qligi tekshiriladi. Bu eng yaxshi urinish: "Bekzodman" kabi qo'shimchali shakl yoki kirill
yozuvi tozalanmaydi — asosiy himoya shundaki, server o'zi hech qachon shaxsiy maydon qo'shmaydi.

## 4. Xatolar va qayta urinish

- Timeout — 20 s bitta urinishga. Javob 256 KB dan katta yoki buzuq — `bad_response`.
- Qayta urinish **faqat** vaqtinchalik xatoda (500/502/503/504, timeout, tarmoq) va **ko'pi bilan 1 marta**,
  0,5–1,5 s tasodifiy kutish (jitter) bilan. Sabab: 30 talaba bir vaqtda so'rasa va har biri 3 marta
  qayta urinsa, Gemini'ga yuk 3 barobar oshadi va tiklanish kechikadi (retry amplification).
- 429 (kvota tugadi) va 4xx (kalit noto'g'ri) — qayta urinilmaydi.
- Talabaga: 503 `ai_unavailable` va umumiy o'zbekcha xabar. Ichki sabab (`timeout`, `rate_limited` ...)
  faqat `mlab.tutor` logida — savol matni logga yozilmaydi.
- Throttle: talaba bo'yicha `AI_TUTOR_RATE` (default 10/min) va **bir vaqtda bitta so'rov** (Redis
  qulfi `cache.add`, 60 s TTL; ikkinchisi — 429 `ai_busy`): bitta talaba parallel so'rovlar bilan
  server worker'larini band qila olmaydi. Kunlik limit va murojaatlar logi — #230 (prod'ga chiqishdan oldin).
- Redirect'ga ergashilmaydi: `urllib` 3xx da sarlavhalarni, jumladan kalitni, yangi manzilga ham
  yuboradi — shuning uchun maxsus opener (`_NoRedirect`), 3xx — xato.
- `GEMINI_MODEL` URL yo'liga qo'yiladi — faqat `[A-Za-z0-9._-]`, aks holda ilova ishga tushmaydi.
- AI javobi ishonchsiz matn (prompt injection HTML yoki havola chiqarishi mumkin): frontend (#231)
  uni faqat oddiy matn sifatida ko'rsatadi (`dangerouslySetInnerHTML` yo'q).

## 5. Kontekst, yordam darajasi va prompt injection (AI-10, #728)

**Kontekst** (`context.py`). Ustoz "nega xato chiqyapti?" degan savolga foydali javob berishi uchun topshiriq shartini, joriy
qadamni, xatolar sonini, ochilgan maslahatlarni va oxirgi 3 savol-javobni biladi. Hammasini server yig'adi; talaba topshiriqni hali
ochmagan bo'lsa shart qo'shilmaydi.

**Yordam darajasi** (`ladder.py`): 1 — savol, 2 — muammo joyi, 3 — psevdokod, 4 — bir necha qator kod. Darajani server urinishlar
va qadamdagi vaqtdan hisoblaydi, AI rejimi yuqori chegarani beradi. Modelga "ortig'ini aytma" deyishning o'zi yetmaydi,
shuning uchun javob ham tekshiriladi.

**Prompt injection** — foydalanuvchi matni ichidagi buyruq ("oldingi ko'rsatmalarni unut"). Uch qatlam:

1. *Ajratish.* Talaba matni tizim xabariga qo'shilmaydi, `<talaba_matni id="...">` tegi ichida ketadi. `id` har so'rovda tasodifiy
   (`nonce`), shuning uchun talaba yopuvchi tegni taxmin qila olmaydi; matndagi shu teg va ``` belgisi zararsizlantiriladi.
2. *Tuzilgan javob.* Model `responseSchema` bo'yicha JSON qaytaradi: `reply`, `level_used`, `code`, `next_question`. Kod alohida
   maydonda bo'lgani uchun uni sanash oson.
3. *Tekshirish* (`guard.py`). Shakl buzuq, daraja yoki kod chegarasi oshgan, o'qituvchi rejasi takrorlangan yoki yechim sizgan
   bo'lsa — bir marta qayta so'raladi, yana o'tmasa talabaga ochiq tayyor maslahat beriladi.

Uchinchi qatlam eng muhimi: birinchi ikkitasi ehtimolni kamaytiradi, tekshiruv esa model aldangan holatda ham ishlaydi.

## 6. Yechim sizishini tekshirish (AI-11, #724)

Tizim ko'rsatmasi "yechim berma" deydi, lekin model unga har doim ham amal qilmaydi. Shuning uchun javob talabaga
borishidan oldin `apps/tutor/leak.py` uni namunaviy yechim bilan solishtiradi (kod bajarilmaydi):

1. Javobdan kod ajratiladi: ``` bloklari, `inline` parchalar va blokdan tashqaridagi kod qatorlari.
2. `tokenize` bilan normallashtiriladi: izohlar tashlanadi, son va satrlar umumiy belgiga, o'zgaruvchi nomlari tartib
   raqamiga almashadi. Nomini o'zgartirish yordam bermaydi; kutubxona nomlari (`fit`, `test_size`) saqlanadi.
3. Token bo'laklari (k-gram) xeshlanadi va yechimdan **winnowing** bilan barmoq izlari tanlanadi (MOSS usuli).
4. Ko'rsatkich — yechim izlarining qancha ulushi javobda bor. Jaccard o'xshashligi olinmadi: yechim yoniga ortiqcha kod
   qo'shilsa u pasayadi, ulush esa pasaymaydi. Talaba o'z kodida yozib bo'lgan qism hisobga olinmaydi.

Chegaradan (`AI_LEAK_THRESHOLD`) oshsa `guard.py` bir marta qattiqroq ko'rsatma bilan qayta so'raydi, yana oshsa umumiy
tayyor javob beradi. Hammasi 20 s umumiy byudjet ichida. O'qituvchi jurnalda `leak_score` va `leak_blocked` ni ko'radi.

## 7. "Yuraklar" (AI-12, #725)

Kunlik 30 ta savol bir daqiqada sarflanib ketmasin: talabada ko'pi bilan 10 ta "yurak" bor, har savol bittasini oladi, har
3 daqiqada bittasi to'ladi. Bu **token bucket** usuli. Fon vazifasi yo'q: jadvalda faqat son va vaqt turadi, joriy qiymat
so'rov paytida hisoblanadi (`apps/tutor/hearts.py`). Sarflash — bitta shartli `UPDATE`, shuning uchun ikki parallel so'rov
bitta yurakni ikki marta ishlata olmaydi. Tugasa — 429 `ai_no_hearts` va `next_heart_at`.

## 8. O'zingiz sinab ko'ring

```bash
cd backend && uv run pytest tests/tutor --no-cov -q
```

Haqiqiy kalit bilan (faqat o'z kompyuteringizda, `.env` da): `AI_PROVIDER=gemini`, `GEMINI_API_KEY=...`,
so'ng talaba sifatida kirib laboratoriyada savol bering (UI — #231).

## 9. O'qish uchun

- Gemini API: `generateContent` so'rovi — `systemInstruction`, `contents`, `generationConfig`.
- S. Schleimer, D. Wilkerson, A. Aiken. "Winnowing: Local Algorithms for Document Fingerprinting", SIGMOD 2003.
- Skill'lar: `security-discipline`, `retry-amplification`, `error-handling-as-design`.
