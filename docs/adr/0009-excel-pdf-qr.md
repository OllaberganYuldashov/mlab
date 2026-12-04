# ADR-0009: Excel, PDF va QR kutubxonalari (hisobot va sertifikat)

- **Sana:** 2026-12-04
- **Holat:** Qabul qilindi (#300, I5-01)

## Kontekst
I5 da fayl yaratadigan talablar bor: baholash jurnali va hisobotlar Excel'da (GRD-04, RPT-01 — Must),
hisobotlar PDF'da (RPT-02 — Should), 90+ ball uchun PDF sertifikat QR bilan (GRD-05, GRD-06 — Must).
Hamma fayl **serverda yaratiladi va faqat yoziladi** (Excel import talabi yo'q). Matnda o'zbek lotin
yozuvi (`oʻ`, `gʻ` — U+02BB) va FIO'larda kirill bo'lishi mumkin. Prod — bitta server, Docker image
`python:3.12-slim` asosida (ADR-0004); tizim kutubxonalari qancha kam bo'lsa, image va xavf shuncha kichik.
Mezonlar: litsenziya (yopiq platformada ishlatish), image hajmi, tizim bog'liqliklari, unicode shrift.

## Variantlar

**Excel**

| Variant | Afzallik | Kamchilik |
| --- | --- | --- |
| A. XlsxWriter (BSD-2) | Faqat yozish uchun mo'ljallangan, bog'liqliksiz, ~2 MB; formatlash, ustun kengligi, `constant_memory` rejimi (katta jurnal) | O'qiy olmaydi (bizga kerak emas) |
| B. openpyxl (MIT) | O'qish va yozish, keng tarqalgan | `et_xmlfile` bog'liqligi, katta faylda xotira ko'p; o'qish imkoniyati ortiqcha |
| C. pandas `to_excel` | Jadval bilan qulay | pandas + numpy (~100 MB) faqat eksport uchun — ortiqcha |

**PDF**

| Variant | Afzallik | Kamchilik |
| --- | --- | --- |
| A. ReportLab (BSD, ochiq yadro) | Manylinux wheel — tizim kutubxonasi kerak emas; canvas (sertifikat maketi) va `platypus` jadvallari (hisobot); o'z QR vidjeti bor | Shrift TTF sifatida ro'yxatdan o'tkaziladi; maket kod bilan (HTML emas); `pillow` bog'liqligi (~6 MB) |
| B. WeasyPrint (BSD) | HTML/CSS'dan PDF — dizayn oson | Pango, HarfBuzz, fontconfig tizim kutubxonalari: image +50–80 MB, yangilanishlarda CVE yuzasi kattaroq |
| C. fpdf2 (LGPL-3.0) | Kichik, sof Python, unicode TTF | LGPL (server uchun mumkin, lekin litsenziya shartini kuzatish kerak); jadvallar ReportLab'dan zaif |

**QR**

| Variant | Afzallik | Kamchilik |
| --- | --- | --- |
| A. ReportLab `QrCodeWidget` | Qo'shimcha paket yo'q, PDF'ga vektor sifatida chiziladi | Faqat PDF ichida (boshqa joyda kerak emas: tekshirish sahifasi QR'ni ko'rsatmaydi, frontend'da QR — ADR-0005) |
| B. segno (BSD) | Sof Python, SVG/PNG | Yangi paket — A bilan ortiqcha |
| C. qrcode (BSD) | Mashhur | PNG uchun Pillow; yangi paket |

## Qaror
- **Excel — XlsxWriter**, **PDF — ReportLab**, **QR — ReportLab'ning o'z `QrCodeWidget`i** (alohida paket yo'q).
- `backend/pyproject.toml`: `xlsxwriter>=3.2,<4`, `reportlab>=4.4,<5`; aniq versiya `uv.lock` da
  (XlsxWriter 3.3.5, ReportLab 4.5.1, Pillow — ReportLab bog'liqligi). `pip-audit` — toza (2026-12-04).
- Shrift: standart PDF shriftlari (Helvetica) faqat Latin-1 — `ʻ` (U+02BB) va kirill chiqmaydi. Sertifikat
  issue'sida (GRD-05) **Noto Sans** TTF (SIL OFL 1.1 — repoga qo'shish va tarqatish mumkin) `backend/assets/fonts/`
  ga qo'shiladi va `pdfmetrics.registerFont` bilan ulanadi; test — PDF'dagi matn `ʻ` bilan.
- Fayllar xotirada yaratiladi (`BytesIO`, XlsxWriter `in_memory`) va javob sifatida beriladi — diskka
  vaqtinchalik fayl yozilmaydi. Katta jurnal (bir necha ming qator) uchun XlsxWriter `constant_memory`.
- Formula injection: Excel'ga yoziladigan foydalanuvchi matni (FIO, izoh) `=`, `+`, `-`, `@` bilan
  boshlansa, formula emas, matn sifatida yoziladi (`write_string`) — eksport issue'larida test bilan.

## Oqibatlar
- Image ~16 MB kattalashadi (ReportLab 7 MB, Pillow 6 MB, XlsxWriter 2 MB, charset-normalizer 1 MB);
  tizim paketi qo'shilmaydi.
- Sertifikat va PDF hisobot maketi Python kodida (koordinatalar) — dizayn o'zgarishi HTML'dan qiyinroq.
  Agar R3 da murakkab PDF hisobotlar kerak bo'lsa, WeasyPrint qayta ko'rib chiqiladi (yangi ADR).
- Excel'dan import kerak bo'lsa (hozir talab yo'q) — openpyxl yangi ADR bilan.
