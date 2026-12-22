# Dizayn maketlari

Barcha fayllar statik HTML/CSS/JS ko'rinishida, tashqi CDN va resurslarsiz, mavjud `frontend/src/styles/tokens.css`
rang palitrasi (yorug' A va qorong'i C "IDE") hamda soxta (Faker uslubidagi) ma'lumotlar bilan tayyorlangan.

## Fayllar

- `ui-01-variants.html` — UI-01 (#244, NFR-13): 3 ta umumiy dizayn yo'nalishi (A — sokin akademik, B — zamonaviy yorqin,
  C — qorong'i "IDE"), 1280 px va 1920 px ko'rinish. (Tanlangan: yorug' A + qorong'i C.)
- `lab-variants.html` — Laboratoriya sahifasi (#579; LAB-01, LAB-07, D-01, D-10, D-19): 2 ta interaktiv layout varianti:
  - **Variant A (2 ustun):** chapda faqat topshiriq va qadamlar checklisti (izohlar, urinishlar va AI tutor alohida tablarda), o'ngda maksimal kenglikdagi notebook.
  - **Variant B (3 panelli IDE):** chapda topshiriq/izohlar/urinishlar, markazda raqamli gutter'li notebook, o'ngda yig'iladigan doimiy AI tutor.
  - Ikkala variantda ham: bir qatorli sarlavha (breadcrumb + h1), "● Python tayyor" holati (D-19), notebook ustida sticky amallar paneli (*Hammasini ishga tushirish · Tekshirish · Topshirish · Yordam · Saqlandi 14:25*), tozalangan traceback namunasi (D-10) va yorug'/qorong'i + 1280×768 / 1920×1080 almashtirgichi.
- `monitor-variants.html` — O'qituvchining jonli paneli (#579; MON-01..05, MON-09..10, D-04, J1, J2): 30 ta soxta talaba (uzun F.I.O. bilan) asosida 2 ta interaktiv variant:
  - **Variant A (Plitkalar to'ri):** 5–6 ustunli ixcham grid (30 talaba bir qarashda), yuqorida tezkor yordam navbati qatori; istalgan plitka bosilganda o'ngda kod drawer'i ochiladi.
  - **Variant B (Guruhlangan ro'yxat + doimiy drawer):** ustuvor guruhlar (*Diqqat talab · Faol · Qolganlar*), uzun ismlarga qulay keng kartochkalar va standart ochiq turuvchi o'ng kod paneli (master-detail).
  - Ikkala variantda ham: ustuvorlik saralashi (*yordam → qiynalmoqda → ishlayapti → faol emas → topshirdi*), bosiladigan legend filtr chiplari (sonlari bilan), "Faqat onlayn" filtri, joriy faoliyat va onlayn/oflayn belgisi, ochiq oyna avtomatik tanlovi, bo'sh holat namunasi, J1 ulanish indikatori (yashil/sariq/qizil), yuqori panelda "Jonli (N)" chipi (J2) hamda yorug'/qorong'i + 1280×768 / 1920×1080 almashtirgichi.

## Brauzerda ko'rish
`git pull`, so'ng faylni lokal brauzerda oching (fayl menejeridan ikki marta bosish, `start docs/design/lab-variants.html`
yoki Linux'da `xdg-open docs/design/lab-variants.html`). GitHub'da "Raw" orqali emas — lokal faylni oching (GitHub HTML'ni chizmaydi).

## Kontrast (WCAG 2.1 AA, oddiy matn ≥ 4.5:1)
Barcha rang juftliklari `frontend/src/styles/tokens.css` (yorug' A va qorong'i C) tokenlaridan olingan.
Holatlar faqat rang bilan emas — belgi (✓ ● ▲ ✋ ○) va matn bilan ham ko'rsatiladi.

## Keyingi qadam (egasi tanlovi)
Maketlarni yorug'/qorong'i rejim va 1280×768 / 1920×1080 o'lchamlarda ko'rib chiqing va #579 issue'ga qisqa javob yozing:
**"Lab: A/B, Monitor: A/B"** (masalan, `Lab: A, Monitor: B`). Shundan so'ng tanlangan variantlarni qurish issue'lari ochiladi.

## Komponent va uslub katalogi (NFR-08, D-20, #590)

Barcha frontend uslublari `frontend/src/styles/` ostida kaskad tartibida (`frontend/src/App.tsx` da yuklanadi) tashkil etilgan. Qotirilgan hex ranglar va xom `z-index` sonlari taqiqlangan (`tokens.test.ts` avtomatik tekshiradi).

### 1. Tokenlar — `frontend/src/styles/tokens.css`
- **Ranglar:** sirt va matn (`--bg`, `--surface`, `--surface-subtle`, `--text`, `--muted`), asosiy urg'u (`--primary`, `--primary-hover`, `--on-primary`, `--accent`, `--nav-bg`, `--nav-text`), chegaralar va fokus (`--line`, `--border`, `--focus`), kod/grafik (`--code-bg`, `--code-text`, `--plot-bg`, `--chart-1..6`), holatlar (`--ok`, `--warn`, `--bad`, `--idle`, `--info` va ularning `*-bg` fonlari). Yorug' (A) va qorong'i (C `data-theme="dark"` / `prefers-color-scheme: dark`) palitralar.
- **Tipografika:** `--font-sans`, `--font-serif`, `--font-mono`, o'lcham shkalasi (`--text-xs`..`--text-2xl`), sarlavhalar (`--h1`, `--h2`, `--h3`), qator balandligi (`--line-height`, `--line-height-tight`).
- **Oraliqlar, burchaklar, soyalar va kengliklar:** `--space-1`..`--space-8`, `--radius-sm`/`--radius`/`--radius-md`/`--radius-lg`/`--radius-pill`, `--shadow-sm`/`--shadow-md`, `--container-default` (`60rem`), `--container-wide` (`90rem`), `--container-narrow` (`24rem`).
- **Ekran chegaralari (breakpoints):** `--bp-sm` (`480px`), `--bp-md` (`720px`), `--bp-lg` (`1200px`). CSS `@media` qoidalari `var()` ni qo'llamasligi sababli media so'rovlarda shu qiymatlar bilan bir xil `px` ishlatiladi.
- **Qatlamlar (`z-index`):** `--z-sticky` (`10`), `--z-header` (`40`), `--z-dropdown` (`50`), `--z-popover` (`60`), `--z-modal` (`1000`), `--z-skip` (`1100`).

### 2. Layout primitivlari va qobiq — `frontend/src/styles/layout.css`
- **Konteynerlar:** `.app` (standart `60rem`), `.app-wide` (keng `90rem`), `.app-narrow` (tor `24rem`).
- **Joylashuv yordamchilari:** `.stack` / `.stack-sm` / `.stack-lg` (vertikal oqim), `.cluster` / `.row` (gorizontal qator), `.grid` (moslashuvchan to'r), `.links`, `.scroll-x`, `.narrow`.
- **Sarlavha va bo'limlar:** `.page-header`, `.section-header`, `.section-header-row`, `.section-header-compact`, `.section-panel`, `.subsection`, `.breadcrumbs`.
- **Yuqori panel (`SiteHeader`):** `.site-header`, `.site-nav`, `.header-icon-btn`, `.xp-chip`, `.live-chip`, `.header-popover`, `.menu-item`.

### 3. Umumiy komponentlar — `frontend/src/styles/base.css`
- **Tugmalar va almashtirgich:** `.btn`, `.btn-primary`, `.btn-secondary`, `.btn-danger`, `.btn-danger-outline`, `.btn-sm`, `.switch`.
- **Formalar:** `.field`, `.field-hint`, `.field-error`, `.checkbox-row`, `.uz-datetime` / `.uz-date` / `.uz-time`, `.file-picker`.
- **Kartochkalar, jadvallar va belgilar:** `.card`, `.cards`, `.table`, `.table-compact`, `.compact-table-wrap` (sticky sarlavha va birinchi ustun), `.compact-list`, `.badge` (`.badge-ok`, `.badge-info`, `.badge-warn`, `.badge-bad`, `.badge-idle`), `.alert` (`.alert-error`, `.alert-success`, `.alert-warn`, `.alert-info`), `.progress-track`, `.avatar-circle`, `.conn-indicator`.
- **Modal va holat komponentlari:** `ConfirmDialog` (`.confirm-backdrop`, `.confirm-dialog`), `EmptyState` va `ErrorState` (`.state-box`, `.state-error`), `Skeleton` (`.skeleton`, `.skeleton-card`, `.skeleton-table`, `prefers-reduced-motion` qo'llab-quvvatlovi).

### 4. Sahifaga xos uslublar — `frontend/src/styles/pages/*.css` va modul fayllari
- `pages/auth.css` — kirish, ro'yxatdan o'tish, rozilik bloki va siyosat sahifasi.
- `pages/home.css` — bosh sahifa hero, talaba va o'qituvchi bosh sahifalari.
- `pages/sections.css` — guruh tablari, qo'shilish havolasi, oynalar va halollik paneli.
- `pages/gradebook.css` — baholash jurnali jadvali, filtrlari va tasdiqlash modali.
- `pages/datasets.css` — datasetlar ro'yxati va grafik/ustun tavsiflari.
- `pages/scores.css` — "Mening ballarim" xulosasi va komponent kartochkalari.
- `pages/profile.css` — profil ma'lumotlari, rasm boshqaruvi va nishonlar (`.badge-list`).
- `pages/reports.css` — o'qituvchi hisobotlari paneli.
- `pages/mydata.css` — "Mening ma'lumotlarim" sahifasi.
- `pages/certificates.css` — sertifikatlar ro'yxati va QR tekshirish sahifasi.
- `pages/student-card.css` — talaba kartasi to'ri va faollik lentasi.
- `pages/status.css` — tizim holati kartochkalari.
- `content.css` — mavzular, ma'ruza (`.lecture-body` `72ch`), test, chat, e'lonlar, glossariy va reyting.
- `lab.css` — laboratoriya, mustaqil ish va dataset laboratoriyasi (3 panelli maket, notebook, AI tutor).
- `monitor.css` — o'qituvchining jonli monitoring paneli (plitkalar, yordam navbati, qadamlar grafigi).
