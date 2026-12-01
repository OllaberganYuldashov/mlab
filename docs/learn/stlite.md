# stlite: Streamlit ilovasi brauzerda

> Kim uchun: loyiha egasi. Maqsad: A15 da talaba yasagan mini-veb ilova qayerda va qanday ishlashini tushunish.
> Qaror: ADR-0008. Holat: qoralama (I4-16a, #254); amalga oshirish tafsilotlari #255 da qo'shiladi. O'qish vaqti: ~5 daqiqa.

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

## 5. Nimani o'rganish kerak
- ADR qanday yoziladi: variantlarni solishtirish va "zerikarli" (boring) variantni himoya qilish — `boring-by-default`.
- Xotira byudjeti: "qancha talaba" emas, "bitta tab qancha RAM" — monoblok profili (NFR-02).
