# Excel va PDF fayllar: XlsxWriter va ReportLab (I5, ADR-0009)

> Talablar: GRD-04, RPT-01 (Excel), RPT-02, GRD-05 (PDF va QR). Qaror va muqobillar — `docs/adr/0009-excel-pdf-qr.md`.

## 1. Excel — XlsxWriter

XlsxWriter faqat yozadi — bizga shunisi kerak (jurnal va hisobotlarni yuklab olish).

```python
import io
import xlsxwriter

buf = io.BytesIO()
book = xlsxwriter.Workbook(buf, {"in_memory": True})  # diskka fayl yozilmaydi
sheet = book.add_worksheet("Jurnal")
bold = book.add_format({"bold": True})
sheet.write_row(0, 0, ["Talaba", "A01", "A02"], bold)
sheet.write_string(1, 0, "=1+1")  # foydalanuvchi matni — doim write_string (formula injection)
sheet.write_number(1, 1, 87.5)
book.close()
data = buf.getvalue()  # HTTP javobi: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
```

Muhim: FIO yoki izoh `=`, `+`, `-`, `@` bilan boshlansa, oddiy `write()` uni formula deb oladi —
Excel ochilganda bajariladi (CSV/formula injection). Foydalanuvchi matni uchun doim `write_string`.

## 2. PDF — ReportLab

Ikki daraja: `canvas` (koordinata bilan chizish — sertifikat) va `platypus` (sahifaga o'zi joylashadigan
paragraflar va jadvallar — hisobot). Koordinata boshi — sahifaning **pastki chap** burchagi, birlik — punkt
(1/72 dyuym).

```python
import io
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas

buf = io.BytesIO()
page = canvas.Canvas(buf, pagesize=landscape(A4))
page.drawCentredString(421, 400, "SERTIFIKAT")
page.save()
```

Shrift: standart `Helvetica` faqat Latin-1 — `Oʻzbekiston` dagi `ʻ` (U+02BB) chiqmaydi. Sertifikatda
TTF shrift (Noto Sans, OFL) ro'yxatdan o'tkaziladi:

```python
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont("NotoSans", "assets/fonts/NotoSans-Regular.ttf"))
page.setFont("NotoSans", 14)
```

## 3. QR — alohida paket shart emas

```python
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing

qr = QrCodeWidget("https://mlab.example.uz/certificates/ABC123")
drawing = Drawing(100, 100)
drawing.add(qr)
renderPDF.draw(drawing, page, 40, 40)  # vektor: chop etganda xira bo'lmaydi
```

## 4. O'zingiz sinab ko'ring

```bash
cd backend && uv run pytest tests/test_grd_05_export_libs.py --no-cov -q
```

## 5. Nimani o'qish kerak

- XlsxWriter hujjati: "Working with Memory and Performance" (`constant_memory`).
- ReportLab User Guide: 2-bob (canvas), 5–7-boblar (platypus, jadvallar).
- OWASP: CSV Injection.

## 6. Amalda: sertifikat (GRD-05, #306)

- `apps/certificates/pdf.py`: `lines()` — matn (test shu ro'yxatni tekshiradi, chunki PDF ichidagi matn shrift
  subset'i tufayli oddiy qidiruvda ko'rinmaydi), `render()` — maket (#521: qo'sh ramka, serif sarlavha, muhr —
  `math.cos/sin` bilan tishli halqa, xira fon belgisi — `Color(..., alpha=0.05)`; `setFillAlpha` keyingi
  `setFillColor` bilan bekor bo'ladi, shuning uchun shaffoflik rangning o'zida). Rasm (universitet logotipi) —
  `drawImage(..., preserveAspectRatio=True, mask="auto")`. Uzun FIO ramkadan chiqmasligi uchun
  `pdfmetrics.stringWidth` bilan shrift o'lchami kichraytiriladi.
- Yaratish `FinalGrade` ning `post_save` signalida (`apps/certificates/signals.py`): API ham, admin ham bir xil
  ishlaydi. Idempotentlik — `(student, course)` noyob indeksi; qayta tasdiqlash yangi hujjat yaratmaydi.
- Raqam tasodifiy (Crockford base32: `I`, `L`, `O`, `U` yo'q — qog'ozdan o'qishda adashmaydi), QR esa alohida
  taxmin qilib bo'lmaydigan `token` ga olib boradi (`/verify/<token>`, GRD-06).

## 7. Amalda: tekshirish va bekor qilish (GRD-06, GRD-07, #307)

- **Ochiq endpoint** (`GET /api/certificates/verify/<token>`): `authentication_classes = ()` — sessiya umuman
  o'qilmaydi, kirgan foydalanuvchi ham xuddi shu javobni oladi (ruxsatga qarab javob o'zgarmaydi → IDOR yo'q).
  Javobda faqat kerakli minimum: holat, raqam, FIO, kurs, o'qituvchi, sana. Hemis ID, ball va bekor qilish
  sababi chiqmaydi ("minimal oshkor qilish" tamoyili).
- **Kalit va raqam farqi:** raqam qog'ozda ochiq yoziladi — u bilan tekshirib bo'lmaydi; tekshirish faqat 192 bitli
  `token` (QR) bilan. Noma'lum va noto'g'ri shakldagi kalit — bir xil 404 (shakl regex bilan bazaga so'rovsiz rad).
- **Rate limit IP bo'yicha** (`CERTIFICATE_VERIFY_RATE`): kalitni taxmin qilib bo'lmaydi, cheklov — yukdan himoya.
- **Kalit loglarga tushmaydi:** `config/observability.py` dagi `safe_path` va `mask_text` `/verify/<token>` ni
  `[REDACTED]` qiladi (Django'ning `Not Found: <yo'l>` yozuvi ham). Javobda `Cache-Control: no-store` —
  bekor qilish darhol ko'rinadi.
- **Bekor qilish Django Admin'da** (SRS 7: admin interfeysi — Django Admin): forma bitta maydonli (`revoke_reason`),
  `save_model` modelni o'zi saqlamaydi — `service.revoke()` ni chaqiradi: `select_for_update` (ikki admin bir vaqtda
  bossa, ikkinchisi xato oladi), audit (`CERTIFICATE_REVOKED`, sabab matni emas — `text_digest`). Bekor qilingan
  sertifikat uchun `has_change_permission` → `False`, sahifa faqat ko'rish rejimida.
- **Ball muzlatiladi va baho tushsa ogohlantirish (#560):** sertifikatdagi `score`, FIO, kurs va o'qituvchi —
  berilgan paytdagi holat (hujjat keyin o'zgarmaydi). Keyin baho 90 dan pastga tushirilsa, sertifikat **avtomatik
  bekor qilinmaydi** (bekor qilish — inson qarori: admin, sabab, audit). O'qituvchi `PUT .../score` javobida va jurnal
  qatorida `certificate_warning: "below_threshold"` ni ko'radi; admin ro'yxatida "Joriy baho: ball < 90" filtri bor.
- **Qayta berish (#560):** unikal cheklov endi qisman — `UNIQUE (student, course) WHERE revoked_at IS NULL`: bir
  vaqtda bitta **faol** sertifikat, bekor qilinganlari tarixda qoladi. Bekor qilingandan keyin ≥ 90 tasdiqlansa —
  yangi raqam va yangi QR kaliti; eski QR havolasi "bekor qilingan" ko'rsatadi. Migratsiyani orqaga qaytarish qayta
  berilgan sertifikat bo'lsa to'xtaydi (to'liq unikal cheklov sig'maydi) — ma'lumot o'chirilmaydi.
