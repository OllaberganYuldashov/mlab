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
