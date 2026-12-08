"""GRD-05 (#306): sertifikat PDF'i (ReportLab canvas, Noto Sans, QR — ADR-0009).

Fayl xotirada yaratiladi (diskka yozilmaydi). Matn `lines()` da — test va maket bir manbadan.
Hemis ID sertifikatda yo'q (GRD-06). QR — tekshirish sahifasi havolasi (`/verify/<token>`).
"""

from __future__ import annotations

import io
from functools import cache
from pathlib import Path

from django.conf import settings
from django.utils.timezone import localtime
from django.utils.translation import gettext as _
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from apps.certificates.models import Certificate

FONT_DIR = Path(settings.BASE_DIR) / "assets" / "fonts"
REGULAR = "NotoSans"
BOLD = "NotoSans-Bold"
UNIVERSITY = "Abu Rayhon Beruniy nomidagi Urganch davlat universiteti"
DEPARTMENT = "Kompyuter ilmlari va sunʼiy intellekt texnologiyalari kafedrasi"
PLATFORM = "MLab"


@cache
def _fonts() -> None:
    pdfmetrics.registerFont(TTFont(REGULAR, str(FONT_DIR / "NotoSans-Regular.ttf")))
    pdfmetrics.registerFont(TTFont(BOLD, str(FONT_DIR / "NotoSans-Bold.ttf")))


def _centred(
    c: Canvas, text: str, x: float, y: float, font: str, size: float, width: float
) -> None:
    """Uzun FIO yoki kurs nomi ramkadan chiqmasin — shrift kichraytiriladi (eng kami 8 pt)."""
    while size > 8 and pdfmetrics.stringWidth(text, font, size) > width:
        size -= 1
    c.setFont(font, size)
    c.drawCentredString(x, y, text)


def verify_path(cert: Certificate) -> str:
    return f"/verify/{cert.token}"


def lines(cert: Certificate) -> list[str]:
    """Sertifikat matni yuqoridan pastga (maket shu tartibda chizadi)."""
    return [
        UNIVERSITY,
        DEPARTMENT,
        _("SERTIFIKAT"),
        cert.full_name,
        _("«%(course)s» kursini %(score)s ball bilan muvaffaqiyatli tamomladi.")
        % {"course": cert.course_title, "score": f"{cert.score:.2f}"},
        _("Oʻqituvchi: %(name)s") % {"name": cert.instructor_name},
        _("Platforma: %(name)s") % {"name": PLATFORM},
        _("Sana: %(date)s") % {"date": localtime(cert.issued_at).strftime("%d.%m.%Y")},
        _("Raqam: %(number)s") % {"number": cert.number},
    ]


def render(cert: Certificate, verify_url: str) -> bytes:
    _fonts()
    buf = io.BytesIO()
    width, height = landscape(A4)
    c = Canvas(buf, pagesize=(width, height))
    c.setTitle(f"{PLATFORM} — {cert.number}")
    c.setAuthor(UNIVERSITY)
    c.setLineWidth(2)
    c.rect(12 * mm, 12 * mm, width - 24 * mm, height - 24 * mm)
    (university, department, title, name, course, teacher, platform, date, number) = lines(cert)
    text_width = width - 50 * mm
    _centred(c, university, width / 2, height - 32 * mm, BOLD, 15, text_width)
    _centred(c, department, width / 2, height - 40 * mm, REGULAR, 12, text_width)
    _centred(c, title, width / 2, height - 64 * mm, BOLD, 34, text_width)
    _centred(c, name, width / 2, height - 88 * mm, BOLD, 24, text_width)
    _centred(c, course, width / 2, height - 102 * mm, REGULAR, 14, text_width)
    c.setFont(REGULAR, 12)
    for i, text in enumerate((teacher, platform, date, number)):
        c.drawString(30 * mm, 62 * mm - i * 8 * mm, text)
    qr = QrCodeWidget(verify_url)
    x1, y1, x2, y2 = qr.getBounds()
    size = 42 * mm
    drawing = Drawing(size, size, transform=[size / (x2 - x1), 0, 0, size / (y2 - y1), 0, 0])
    drawing.add(qr)
    renderPDF.draw(drawing, c, width - 30 * mm - size, 26 * mm)
    c.setFont(REGULAR, 8)
    c.drawRightString(width - 30 * mm, 22 * mm, verify_url)
    c.showPage()
    c.save()
    return buf.getvalue()
