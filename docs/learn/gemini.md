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

`Provider` — bitta metodli interfeys: `answer(TutorPrompt) -> str`.

| Implementatsiya | Qayerda | Nima qiladi |
| --- | --- | --- |
| `FakeProvider` | testlar, bulut sessiyasi, lokal | tarmoqqa chiqmaydi, so'rovni `calls` ga yozadi |
| `GeminiProvider` | prod | Gemini REST API, standart `urllib` (yangi kutubxona yo'q) |

Tanlov — `AI_PROVIDER` muhit o'zgaruvchisi. Fail fast: `gemini` kalitsiz ishga tushmaydi, prod'da `fake`
taqiqlangan (talabaga soxta javob ketmasin). R4 da pullik model — faqat yangi klass, view o'zgarmaydi.

## 3. Shaxsiy ma'lumot (AI-04)

`TutorPrompt` da faqat `system`, `question`, `code`, `topic` bor — FIO yoki Hemis ID uchun joy yo'q.
Talaba ularni savolga yoki kod izohiga o'zi yozsa ham `privacy.redact` almashtiradi: o'z FIO qismlari
(butun so'z), o'z Hemis ID'si, har qanday email → `[ism]`, `[id]`, `[email]`. Testda
(`tests/tutor/test_ai_04_proxy.py`) provayderga ketgan matnda bular yo'qligi tekshiriladi.

## 4. Xatolar va qayta urinish

- Timeout — 20 s bitta urinishga. Javob 256 KB dan katta yoki buzuq — `bad_response`.
- Qayta urinish **faqat** vaqtinchalik xatoda (500/502/503/504, timeout, tarmoq) va **ko'pi bilan 1 marta**,
  0,5–1,5 s tasodifiy kutish (jitter) bilan. Sabab: 30 talaba bir vaqtda so'rasa va har biri 3 marta
  qayta urinsa, Gemini'ga yuk 3 barobar oshadi va tiklanish kechikadi (retry amplification).
- 429 (kvota tugadi) va 4xx (kalit noto'g'ri) — qayta urinilmaydi.
- Talabaga: 503 `ai_unavailable` va umumiy o'zbekcha xabar. Ichki sabab (`timeout`, `rate_limited` ...)
  faqat `mlab.tutor` logida — savol matni logga yozilmaydi.
- Throttle: talaba bo'yicha `AI_TUTOR_RATE` (default 10/min). Kunlik limit va murojaatlar logi — #230.

## 5. O'zingiz sinab ko'ring

```bash
cd backend && uv run pytest tests/tutor --no-cov -q
```

Haqiqiy kalit bilan (faqat o'z kompyuteringizda, `.env` da): `AI_PROVIDER=gemini`, `GEMINI_API_KEY=...`,
so'ng talaba sifatida kirib laboratoriyada savol bering (UI — #231).

## 6. O'qish uchun

- Gemini API: `generateContent` so'rovi — `systemInstruction`, `contents`, `generationConfig`.
- Skill'lar: `security-discipline`, `retry-amplification`, `error-handling-as-design`.
