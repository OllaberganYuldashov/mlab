# Dizayn (UI mini-iteratsiyasi)

- `ui-01-variants.html` — UI-01 (#244, NFR-13): 3 ta dizayn varianti (A — sokin akademik, B — zamonaviy yorqin,
  C — qorong'i "IDE"), har birida bir xil 3 ekran: laboratoriya, o'qituvchining jonli paneli, talaba bosh sahifasi;
  1280 px va 1920 px ko'rinish. Statik HTML, tashqi resurs yo'q, ma'lumotlar soxta.

## Ko'rish
`git pull`, so'ng faylni brauzerda oching (masalan, `xdg-open docs/design/ui-01-variants.html` yoki fayl menejeridan
ikki marta bosish). GitHub'da "Raw" emas — yuklab olib oching (GitHub HTML'ni chizmaydi).

## Kontrast (WCAG 2.1 AA, oddiy matn ≥ 4.5:1)
Har variantdagi matn/fon, ikkilamchi matn, havola, tugma matni va 5 ta holat rangi (jonli panel) fon va kartochka
fonining ikkalasiga nisbatan hisoblangan (WCAG nisbiy yorqinlik formulasi); eng kichik qiymatlar sahifadagi jadvalda.
Holat faqat rang bilan emas — belgi (✓ ● ▲ ✋ ○) va matn bilan ham ko'rsatiladi.

## Keyingi qadam
Egasi variantni tanlaydi ("UI-01: A, B yoki C") → tanlov #245 (UI-02) va `docs/PROGRESS.md` "Egasining qarorlari"ga.
