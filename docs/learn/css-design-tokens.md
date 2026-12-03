# CSS dizayn tokenlari (Design Tokens)

## Bu nima
Dizayn tokenlari — ranglar, shriftlar, oraliqlar, burchak radiuslari va soyalar kabi vizual qiymatlarning yagona ro'yxati bo'lib, brauzerda CSS custom properties (`--bg`, `--surface`, `--text`, `--primary` va h.k.) ko'rinishida saqlanadi. Komponent uslublari aniq rang kodini (`#1d4e89`) emas, balki uning vazifasini (`var(--primary)`) ishlatadi. Shuning uchun butun platformaning ko'rinishini yoki mavzusini (yorug' / qorong'i) faqat bitta fayldagi token qiymatlarini almashtirib o'zgartirish mumkin.

## Nega aynan u tanlandi (va muqobillari)
- **CSS Custom Properties (tanlandi):** yangi kutubxona kerak emas (NFR-15, kichik bundle, qo'shimcha bog'liqlik yo'q), brauzerda ish vaqtida (`data-theme="dark"`) qayta hisoblanadi, qat'iy CSP bilan muammosiz ishlaydi.
- **Tailwind CSS / CSS-in-JS (rad etildi):** build bosqichiga yangi bog'liqlik va o'rganish yukini qo'shadi; CSS-in-JS esa CSP va ish vaqti tezligiga qo'shimcha talab qo'yadi.
- **Sass o'zgaruvchilari (`$primary`) (rad etildi):** kompyuterda build paytida qotirilib ketadi, shuning uchun foydalanuvchi tanlagan yorug'/qorong'i rejimni brauzerda qayta yig'masdan almashtira olmaydi.

## Bizning loyihada qayerda ishlatilgan
- [tokens.css](../../frontend/src/styles/tokens.css) — UI-01 **A (sokin akademik)** yorug' palitrasi, shriftlar, oraliqlar, radiuslar va soyalar (UI-02, #245).
- [base.css](../../frontend/src/styles/base.css) — umumiy komponentlar: sarlavha/navigatsiya (`.site-header`), tugmalar (`.btn-primary`, `.btn-secondary`, `.btn-danger`), forma maydonlari (`.field`), kartochkalar (`.card`), jadvallar (`.table`), xabarlar (`.alert-*`), badge'lar (`.badge-*`) va klaviatura fokusi (`:focus-visible`).
- [content.css](../../frontend/src/styles/content.css), [lab.css](../../frontend/src/styles/lab.css), [monitor.css](../../frontend/src/styles/monitor.css) — sahifa uslublari; qotirilgan hex ranglarsiz faqat semantik tokenlardan foydalanadi.
- [tokens.test.ts](../../frontend/src/styles/tokens.test.ts) — har bir rang juftligi uchun WCAG 2.1 AA kontrast chegarasini (matn ≥ 4.5:1, chegara/fokus ≥ 3:1) avtomatik tekshiradigan unit test.
- [ui-01-variants.html](../design/ui-01-variants.html) — egasi tanlagan A (yorug') va C (qorong'i, #262) mock-up'lari.

## Asosiy tushunchalar
1. **Semantik nomlash:** `--navy-700` emas, `--primary` yoki `--nav-bg` deyiladi. Chunki qorong'i rejimda (`#262`, C palitrasi) `--primary` to'q ko'kdan havorangga (`#38bdf8`) o'zgaradi, lekin komponent CSS kodi umuman o'zgarmaydi.
2. **Sirt va matn juftliklari:** `--bg` (sahifa foni `#f7f5f0`) va `--surface` (kartochka/forma oq foni `#ffffff`) ajratilgan; har bir holat rangining o'z juft foni bor (`--ok` + `--ok-bg`, `--bad` + `--bad-bg` va b.).
3. **WCAG 2.1 AA kontrast:** oddiy matn uchun kamida **4.5:1**, kiritish maydoni chegarasi va fokus halqasi uchun kamida **3.0:1**. A palitrasidagi asosiy ko'rsatkichlar:
   - `--text` (`#1f2933`) / `--bg` (`#f7f5f0`) — **13.5:1**
   - `--muted` (`#52606d`) / `--bg` (`#f7f5f0`) — **5.9:1**
   - `--primary` (`#1d4e89`) / `--bg` (`#f7f5f0`) — **7.7:1**
   - `--on-primary` (`#ffffff`) / `--primary` (`#1d4e89`) — **8.4:1**
   - Holat ranglari (`--ok`, `--warn`, `--bad`, `--idle`, `--info`) fon va o'z `-bg` juftlarida — **≥ 5.0:1**.
4. **Klaviatura fokusi (`:focus-visible`):** sichqoncha bilan bosganda bezovta qilmaydi, lekin `Tab` bilan yurganda 3 px qalinlikdagi aniq kontur ko'rsatadi (`.site-header` ichida esa oq rangda).
5. **Yuklanish tartibi:** `App.tsx` da `tokens.css` har doim `base.css` va qolgan CSS fayllardan oldin import qilinadi.

## Rasmiy hujjat va yaxshi manbalar
- MDN — Using CSS custom properties: https://developer.mozilla.org/en-US/docs/Web/CSS/Using_CSS_custom_properties
- W3C WCAG 2.1 — Contrast (Minimum) 1.4.3 va Non-text Contrast 1.4.11: https://www.w3.org/TR/WCAG21/#contrast-minimum

## Qorong'i rejim (C palitrasi) va mavzu almashtirgich (#262)
- `tokens.css` da UI-01 **C ("IDE")** qorong'i palitrasi ikki selektor ostida beriladi:
  - `:root[data-theme="dark"]` — foydalanuvchi header'dan **"Qorong'i"** ni tanlaganda;
  - `@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { ... } }` — **"Tizim"** rejimida operatsion tizim qorong'i bo'lsa.
- **Miltillashsiz yuklanish (FOUC yo'q):** `frontend/public/theme-init.js` fayli `index.html` dagi `<head>` ichida sinxron yuklanadi (`script-src 'self'` qat'iy CSP bilan mos), `localStorage` dan tanlovni `try/catch` bilan o'qib birinchi chizilishdan oldin `data-theme` ni o'rnatadi.
- **CodeMirror, matplotlib va stlite:** CodeMirror 6 `Compartment` orqali mavzu o'zgarganda jonli qayta bo'yaladi (tahrirlash va o'qituvchining faqat-o'qish rejimida ham); matplotlib grafiklari `--plot-bg` (oq fon + ramka) bilan qorong'i rejimda ham aniq o'qiladi; `tokens.test.ts` A va C palitralarining ikkalasida barcha 35+ juftlik WCAG 2.1 AA (≥ 4.5:1) ekanini tekshiradi.

## Kichik mashq
1. `frontend/src/styles/tokens.css` da `--primary` qiymatini vaqtincha och kulrangga (`#cccccc`) o'zgartiring va `cd frontend && npx vitest run src/styles/tokens.test.ts` buyrug'ini ishga tushiring — kontrast testi qaysi juftliklar WCAG AA dan yiqilganini aniq nisbat bilan ko'rsatadi.
2. O'zgarishni ortga qaytaring (`git checkout -- frontend/src/styles/tokens.css`).
