"""GRD-04, GRD-05, RPT-01, RPT-02 (I5-01, ADR-0009): tanlangan kutubxonalar kontrakti.

Eksport kodi keyingi issue'larda; bu test kutubxonalar o'rnatilgani va ADR'dagi foydalanish
usuli (xotirada yaratish, QR ReportLab vidjeti, formula injection'ga qarshi `write_string`)
ishlashini ushlaydi.
"""

from __future__ import annotations

import io
import zipfile

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas


def test_grd_04_xlsx_in_memory_and_user_text_is_not_formula() -> None:
    import xlsxwriter

    buf = io.BytesIO()
    book = xlsxwriter.Workbook(buf, {"in_memory": True})
    sheet = book.add_worksheet("Jurnal")
    sheet.write_string(0, 0, '=HYPERLINK("http://x")')
    sheet.write_string(1, 0, "Oʻzbekiston")
    sheet.write_number(1, 1, 87.5)
    book.close()
    with zipfile.ZipFile(io.BytesIO(buf.getvalue())) as xlsx:
        sheet_xml = xlsx.read("xl/worksheets/sheet1.xml").decode()
        strings = xlsx.read("xl/sharedStrings.xml").decode()
    assert "<f>" not in sheet_xml  # formula yo'q — matn sifatida
    assert "=HYPERLINK" in strings
    assert "Oʻzbekiston" in strings


def test_grd_05_pdf_with_vector_qr_in_memory() -> None:
    buf = io.BytesIO()
    page = canvas.Canvas(buf, pagesize=landscape(A4))
    page.drawCentredString(421, 400, "SERTIFIKAT")
    drawing = Drawing(100, 100)
    drawing.add(QrCodeWidget("https://mlab.example.uz/certificates/ABC123"))
    renderPDF.draw(drawing, page, 40, 40)
    page.save()
    pdf = buf.getvalue()
    assert pdf.startswith(b"%PDF-")
    assert pdf.rstrip().endswith(b"%%EOF")
