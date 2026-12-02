# stlite: Streamlit ilovasi brauzerda

> Kim uchun: loyiha egasi. Maqsad: A15 da talaba yasagan mini-veb ilova qayerda va qanday ishlashini tushunish.
> Qaror: ADR-0008. Holat: amalga oshirildi (I4-16b, #255). O'qish vaqti: ~7 daqiqa.

## 1. Streamlit nima?
Streamlit — Python'da bir necha qatorda veb-ilova yozish kutubxonasi: `st.slider("Maydon", 20, 200)` — slayder,
`st.write(model.predict(...))` — natija. Odatda u **serverda** ishlaydi: har foydalanuvchi uchun Python jarayoni.
Bizda bu mumkin emas — talaba kodi serverda bajarilmaydi (AGR-03).

## 2. stlite nima qiladi?
stlite — Streamlit'ning **Pyodide** (brauzerdagi Python, `pyodide.md` darsiga qarang) ustiga ko'chirilgan nusxasi.
Streamlit'ning "server" qismi brauzerdagi Web Worker'da ishlaydi, interfeysi esa sahifada. Natijada talaba
kompyuterida to'liq Streamlit ilova ishlaydi, platforma serveri faqat fayllarni beradi.

## 3. Nega bir vaqtda bitta Python?
Laboratoriyaning o'z Python'i (Pyodide worker) bor. stlite ikkinchi Python ochadi va unga pyarrow, altair,
streamlit kabi qo'shimcha paketlar kerak (~12 MB). Monoblokda (8 GB RAM) ikkala Python'ni birga ushlash tabni
og'irlashtiradi. Shuning uchun "Ilovani ishga tushirish" bosilganda laboratoriya Python'i to'xtaydi (kod saqlangan,
o'zgaruvchilar yo'qoladi), "To'xtatish" bosilganda — qaytadan ishga tushadi.

## 4. Fayllar qayerdan?
Pyodide bilan bir xil qoida (ADR-0006): hamma narsa **o'z serverimizdan**, build vaqtida SHA-256 bilan tekshirilib
olinadi. Tashqi CDN talaba sahifasida yo'q.

## 5. Talaba qanday ishlatadi?
1. Laboratoriyada (M22 — A15, yoki istalgan mavzuda) kod katagining **birinchi qatoriga `# app.py`** yozadi va
   ostida oddiy Streamlit kodi: `import streamlit as st`, `st.number_input(...)`, `st.metric(...)`.
2. Notebook ostidagi "Veb ilova (Streamlit)" panelida **"▶ Ilovani ishga tushirish"** — ilova shu yerning o'zida
   chiqadi. Birinchi marta ~10 s (Streamlit va paketlar yuklanadi), keyin brauzer keshidan.
3. Kod o'zgarsa — "↻ Qayta ishga tushirish"; tugagach — "■ To'xtatish" (notebook Python'i qayta tayyorlanadi).
4. `import mlab` va `mlab.load("iris")` ilovada ham ishlaydi — notebook'dagi bilan bir xil modul (`src/lab/mlab.ts`).

## 6. Bitta "hiyla": worker fayli
stlite paketida Python worker'i JS ichiga `data:` URL sifatida joylangan va `blob:` orqali ishga tushiriladi.
Bizning prod CSP (`script-src 'self'`) buni haqli ravishda bloklaydi. CSP'ni bo'shatish (`blob:`, `data:`) o'rniga
build skripti (`frontend/scripts/fetch-pyodide.mjs`) worker'ni alohida `stlite-worker.js` fayliga chiqaradi va
havolani shu faylga almashtiradi. Natija: **CSP o'zgarmadi**, hamma fayl o'z serverdan. stlite yangilanib bu naqsh
o'zgarsa — build xato bilan to'xtaydi (jim buzilmaydi).

## 7. Xotira (o'lchov, 2026-12-01)
Headless Chromium, butun brauzer RSS o'sishi: laboratoriya Python'i + pandas ≈ **260 MB**, stlite ilovasi ≈ **710 MB**.
Bir vaqtda bittasi ishlagani uchun tab ~1–1,5 GB byudjet ichida qoladi. Haqiqiy monoblokda Chrome Task Manager bilan
qayta tekshirish — I4 yakunida (#233).

## 8. Nimani o'rganish kerak
- ADR qanday yoziladi: variantlarni solishtirish va "zerikarli" (boring) variantni himoya qilish — `boring-by-default`.
- Xotira byudjeti: "qancha talaba" emas, "bitta tab qancha RAM" — monoblok profili (NFR-02).
