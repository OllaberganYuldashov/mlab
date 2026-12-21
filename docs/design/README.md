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
