# ADR-0008: A15 mini-veb ilovasi uchun stlite (brauzerda Streamlit)

- **Sana:** 2026-12-01
- **Holat:** Qabul qilindi (I4-16a, #254). Amalga oshirish — #255, Caddyfile — #256 (`needs:owner`).

## Kontekst
LAB-08: A15 ("Modelni mini-veb ilovaga tayyorlash", M22) talabasi o'qitilgan modelni oddiy veb-ilova ko'rinishida
sinab ko'rishi kerak (forma → bashorat). Cheklovlar:

- AGR-03: talaba kodi hech qachon server jarayonida bajarilmaydi — faqat brauzerda yoki sandbox konteynerida.
- LAB-03 / ADR-0006: Pyodide va paketlar o'z serverdan, SHA-256 bilan; tashqi CDN talaba sahifasida yo'q.
- NFR-02: monoblok (i5, 8 GB RAM, Chrome), brauzer tabi ~1–1,5 GB.
- ADR-0006: Pyodide 314.0.7 (Python 3.14) — laboratoriya worker'ida.

## O'lchovlar (2026-12-01, npm va `pyodide-lock.json` 314.0.7 dan)
- `@stlite/browser`: 1.12.2 (2026-11-11), 1.12.3 (2026-11-22), 1.13.0 (2026-11-29). Paket 109 MB, shundan
  ~76 MB source map (yetkazilmaydi); JS ~33 MB, lekin bo'laklarga ajratilgan — asosiy `index` 4,3 MB, Plotly
  (6,7 MB), deck.gl (4,2 MB), ECharts va h.k. faqat shu vidjet ishlatilganda yuklanadi.
- Ichidagi wheel'lar: `streamlit-1.65.0-cp314-none-any.whl` (2,0 MB) va `stlite_lib-0.1.0` — **cp314**, ya'ni
  bizning Pyodide 314 qatori bilan bir ABI. `mount()` `pyodideUrl` va `wheelUrls` parametrlarini qabul qiladi —
  o'z serverdan berish mumkin.
- streamlit 1.65 bog'liqliklari va Pyodide 314.0.7 lock'idagi holati:

| Paket | Lock'da | Hajm | Izoh |
| --- | --- | --- | --- |
| pyarrow 22.0.0 | bor (wasm) | 10,0 MB | eng katta; streamlit `<26,>=7` |
| altair 6.0.0 (+ jsonschema, referencing, rpds-py, attrs, jsonschema-specifications, narwhals, jinja2, markupsafe) | bor | ~1,6 MB | |
| protobuf 7.34.1 | bor (wasm) | 0,25 MB | streamlit `<8` |
| starlette 1.0.0, anyio 4.13, sniffio, idna | bor | ~0,2 MB | |
| pyodide-http, typing-extensions, tzdata, pyodide-unix-timezones | bor | kichik | |
| numpy, pandas, pillow, packaging, python-dateutil, pytz, six | **allaqachon** `pyodide.lock.json` da | — | |
| python-multipart, itsdangerous | **yo'q** | kichik | sof Python — PyPI'dan (seaborn kabi, digest bilan) |

  Qo'shimcha yuklama: ~12–13 MB wheel + ~5–8 MB stlite JS (asosiy bo'lak va kerakli vidjetlar) — birinchi ochilishda,
  keyin brauzer keshidan (`immutable`).

## Variantlar
| Variant | Afzallik | Kamchilik |
| --- | --- | --- |
| **A. stlite (`@stlite/browser`)** | Haqiqiy Streamlit API (`st.slider`, `st.button`, `st.write`) — kursdan keyin ham foydali; brauzerda (AGR-03); `pyodideUrl` bilan o'z serverdan | Yangi bog'liqlik; ~20 MB qo'shimcha; ikkinchi Python (xotira) |
| B. Mavjud Pyodide + o'zimizning "mini-forma" (HTML forma → `predict_one`) | Yangi texnologiya yo'q, xotira oshmaydi | Streamlit emas — M22 ma'ruzasi va topshiriq maqsadi ("veb-ilova") to'liq bajarilmaydi; forma generatorini o'zimiz yozamiz va qo'llab-quvvatlaymiz |
| C. Serverda Streamlit (har talabaga jarayon) | To'liq Streamlit | AGR-03 ga zid (talaba kodi serverda), xavfsizlik va resurs — rad |
| D. Gradio-lite (`@gradio/lite`) | Shunga o'xshash, Pyodide'da | Kursda Streamlit o'qitiladi (M22); Pyodide versiyasi bizniki bilan mos kelishi kafolatsiz; jamoasi kichikroq |

## Qaror
1. **A — stlite**, versiya **1.12.2** (kamida 2 haftalik; ADR-0006 qoidasi). 1.12.3/1.13.x ga o'tish — alohida PR,
   2 hafta o'tgach. Ichidagi wheel'lar cp314 — Pyodide 314.0.7 bilan mosligi #255 da e2e bilan tasdiqlanadi; mos
   kelmasa — stlite'ning o'z Pyodide versiyasini ham o'z serverdan beramiz (ikkinchi lock), CDN emas.
2. **Yetkazish — ADR-0006 "B" naqshi:** `fetch-pyodide.mjs` lock'iga streamlit bog'liqliklari (jadvaldagi lock'da bor
   paketlar SHA-256 bilan, python-multipart va itsdangerous — PyPI digest bilan) qo'shiladi; stlite JS va wheel'lari
   npm paketidan (`--save-exact`, `package-lock.json` integrity) `public/stlite/<versiya>/` ga build vaqtida
   ko'chiriladi, source map'lar ko'chirilmaydi. `mount({ pyodideUrl: "/pyodide/314.0.7/pyodide.mjs", wheelUrls })`.
   Repoga binar fayl tushmaydi.
3. **Xotira (NFR-02):** bir vaqtda bitta Python. A15 sahifasida "Ilovani ishga tushirish" laboratoriya worker'ini
   to'xtatadi (`terminate()`, LAB-06 dagi kabi — foydalanuvchiga ogohlantirish: o'zgaruvchilar yo'qoladi, kod saqlangan),
   "To'xtatish" — `controller.unmount()` va laboratoriya worker'i qayta ishga tushadi. Shunda tab byudjeti ADR-0006
   dagidan oshmaydi (pyarrow + streamlit ~150–250 MB qo'shimcha taxmin — #255 da Chrome `performance.memory` bilan
   o'lchanadi va `docs/iterations/I4.md` ga yoziladi).
4. **Ilova kodi:** talabaning A15 notebook'idagi belgilangan katak (yoki `app.py` katagi) — `files: {"app.py": ...}`;
   model `pickle` fayli shu Python ichida yaratiladi (serverga yuborilmaydi). Yashirin testlar stlite'ga ham yuborilmaydi.
5. **CSP:** stlite JS'ida brauzer yo'lida `eval`/`new Function` topilmadi (`eval("require")` — faqat Node tarmog'i).
   Kutilayotgan siyosat ADR-0006 dagi bilan bir xil: `script-src 'self' 'wasm-unsafe-eval'`, `worker-src 'self' blob:`
   bo'lishi mumkin (stlite worker'ni blob'dan yaratsa). `'unsafe-eval'` qo'shilmaydi. Aniq ro'yxat #255 da Playwright
   prod CSP bilan tekshiriladi; Caddyfile o'zgarishi — #256 (`needs:owner`). Tashqi domen (masalan, deck.gl `maki`
   ikonalari jsDelivr'dan) CSP bilan yopiq qoladi — kursda xarita vidjeti ishlatilmaydi.
6. **Xavfsizlik chegarasi** — ADR-0006 6-band bilan bir xil: stlite worker'i bir origin'da, cookie yuboriladi, lekin
   CSRF token yo'q; sessiya yoki token uzatilmaydi.

## Oqibatlar
- Frontend image ~20 MB kattalashadi; A15 dan boshqa sahifalar bundle'i o'zgarmaydi (dinamik `import()`).
- Yangi bog'liqlik: `@stlite/browser` (Apache-2.0). Yangilash — PR orqali, 2 haftalik qoida bilan.
- Laboratoriya kerneli va stlite navbatma-navbat ishlaydi — talaba uchun bitta qo'shimcha qadam, lekin 8 GB monoblokda
  tab qulamaydi.
- Qayta ko'rish: o'lchangan xotira byudjetdan oshsa — B variantga (mini-forma) qaytish (#255 da qaror).
- Dars: `docs/learn/stlite.md` (#255 da to'ldiriladi).

## Amalga oshirish natijasi (#255, 2026-12-01)
- **Worker:** stlite 1.12.2 worker'ini `data:` URL → `blob:` → `importScripts` orqali ochadi; prod CSP buni bloklaydi.
  `fetch-pyodide.mjs` worker'ni `public/stlite/<v>/stlite-worker.js` ga chiqaradi va bundle'dagi havolani almashtiradi
  (naqsh topilmasa build to'xtaydi). Natija: **CSP o'zgarishsiz ishlaydi** (`blob:`, `data:`, `'unsafe-eval'` kerak emas) —
  Playwright e2e (`stlite.spec.ts`) prod CSP bilan, tashqi so'rov 0. #256 faqat `/stlite/` keshi uchun qoladi.
- **Pyodide 314.0.7 bilan mos** (ikkinchi lock kerak emas): lock'ga 20 ta Pyodide paketi (micropip, pyarrow, altair,
  protobuf, starlette, anyio va bog'liqliklari) va 2 ta PyPI wheel'i SHA-256 bilan qo'shildi.
- **Xotira:** brauzer RSS o'sishi — laboratoriya (Pyodide + pandas) ≈ 260 MB, stlite ≈ 710 MB; bir vaqtda bittasi —
  byudjet ichida, B variantga qaytish shart emas.
- **Ilova kodi:** birinchi qatori `# app.py` bo'lgan kod katagi; `mlab.py` moduli ham beriladi.
