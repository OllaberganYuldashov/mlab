"""GRD-05 (#306, #521): sertifikat PDF'i (ReportLab canvas, Noto Sans/Serif, QR — ADR-0009).

Fayl xotirada yaratiladi (diskka yozilmaydi). Matn `lines()` da — test va maket bir manbadan.
Maket (#521, egasining 2026-12-08 qarori): chapda universitet, o'ngda MLab logotipi; qo'sh ramka,
muhr, imzo chizig'i, QR. Jami ball sertifikatda ko'rsatilmaydi (u talabaning natijalar sahifasida).
Hemis ID sertifikatda yo'q (GRD-06). QR — tekshirish sahifasi havolasi (`/verify/<token>`).
"""

from __future__ import annotations

import io
import math
from functools import cache
from pathlib import Path
from typing import Any

from django.conf import settings
from django.utils.timezone import localtime
from django.utils.translation import gettext as _
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import Color, HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from apps.certificates.models import Certificate

FONT_DIR = Path(settings.BASE_DIR) / "assets" / "fonts"
REGULAR = "NotoSans"
BOLD = "NotoSans-Bold"
SERIF = "NotoSerif"
SERIF_BOLD = "NotoSerif-Bold"
SERIF_ITALIC = "NotoSerif-Italic"
# Universitet logotipi (egasi beradi: urdu.uz) — fayl bo'lmasa chap joy bo'sh qoladi.
UNIVERSITY_LOGO = Path(settings.BASE_DIR) / "assets" / "images" / "urdu-logo.png"
UNIVERSITY = "Abu Rayhon Beruniy nomidagi Urganch davlat universiteti"
DEPARTMENT = "Kompyuter ilmlari va sunʼiy intellekt texnologiyalari kafedrasi"
PLATFORM = "MLab"

# #515: MLab logotipi — `frontend/public/favicon.svg` geometriyasi (64x64, y pastga).
LOGO_PRIMARY = "#1d4e89"
LOGO_ACCENT = "#f2a900"
LOGO_PATH = ((16, 46), (16, 18), (32, 34), (48, 18), (48, 46))
LOGO_NODES = ((16, 46), (16, 18), (48, 18), (48, 46))
LOGO_HUB = (32, 34)

NAVY = HexColor(LOGO_PRIMARY)
GOLD = HexColor("#b8892b")  # bosma uchun to'q oltin
GOLD_LIGHT = HexColor("#e6d3a3")
PAPER = HexColor("#fcfaf4")
INK = HexColor("#1f2933")
MUTED = HexColor("#5b6470")
WHITE = HexColor("#ffffff")


@cache
def _fonts() -> None:
    for name, file in (
        (REGULAR, "NotoSans-Regular.ttf"),
        (BOLD, "NotoSans-Bold.ttf"),
        (SERIF, "NotoSerif-Regular.ttf"),
        (SERIF_BOLD, "NotoSerif-Bold.ttf"),
        (SERIF_ITALIC, "NotoSerif-Italic.ttf"),
    ):
        pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / file)))


def _fit(text: str, font: str, size: float, width: float) -> float:
    """Uzun FIO yoki kurs nomi ramkadan chiqmasin — shrift kichraytiriladi (eng kami 8 pt)."""
    while size > 8 and pdfmetrics.stringWidth(text, font, size) > width:
        size -= 0.5
    return size


def _centred(
    c: Canvas, text: str, x: float, y: float, font: str, size: float, width: float
) -> float:
    size = _fit(text, font, size, width)
    c.setFont(font, size)
    c.drawCentredString(x, y, text)
    return size


def _mark(c: Canvas, x: float, y: float, size: float, color: Any, accent: Any) -> None:
    """MLab "M" grafi (fonsiz) — pastki chap burchagi (x, y), 64 birlikli katak."""
    k = size / 64

    def pt(px: float, py: float) -> tuple[float, float]:
        return x + px * k, y + (64 - py) * k  # SVG'da y pastga, PDF'da yuqoriga

    c.saveState()
    c.setStrokeColor(color)
    c.setFillColor(color)
    c.setLineWidth(5 * k)
    c.setLineCap(1)
    c.setLineJoin(1)
    path = c.beginPath()
    path.moveTo(*pt(*LOGO_PATH[0]))
    for node in LOGO_PATH[1:]:
        path.lineTo(*pt(*node))
    c.drawPath(path, stroke=1, fill=0)
    for node in LOGO_NODES:
        c.circle(*pt(*node), 5 * k, stroke=0, fill=1)
    if accent is not None:
        c.setFillColor(accent)
        c.circle(*pt(*LOGO_HUB), 6.5 * k, stroke=0, fill=1)
    c.restoreState()


def draw_logo(c: Canvas, x: float, y: float, size: float) -> None:
    """MLab logotipi (ko'k kvadrat, oq "M" graf, sariq markaz) — pastki chap burchagi (x, y)."""
    k = size / 64
    c.saveState()
    c.setFillColor(NAVY)
    c.roundRect(x, y, size, size, 14 * k, stroke=0, fill=1)
    _mark(c, x, y, size, WHITE, None)
    c.setFillColor(HexColor(LOGO_ACCENT))
    c.setStrokeColor(NAVY)
    c.setLineWidth(2 * k)
    c.circle(x + LOGO_HUB[0] * k, y + (64 - LOGO_HUB[1]) * k, 6.5 * k, stroke=1, fill=1)
    c.restoreState()


def draw_university_logo(c: Canvas, x: float, y: float, size: float) -> bool:
    """Universitet logotipi `size` kvadratiga nisbati saqlangan holda; fayl yo'q bo'lsa — False."""
    if not UNIVERSITY_LOGO.is_file():
        return False
    c.drawImage(
        ImageReader(str(UNIVERSITY_LOGO)),
        x,
        y,
        size,
        size,
        preserveAspectRatio=True,
        anchor="c",
        mask="auto",
    )
    return True


def _diamond(c: Canvas, x: float, y: float, r: float) -> None:
    p = c.beginPath()
    p.moveTo(x, y + r)
    p.lineTo(x + r, y)
    p.lineTo(x, y - r)
    p.lineTo(x - r, y)
    p.close()
    c.drawPath(p, stroke=0, fill=1)


def _frame(c: Canvas, width: float, height: float) -> None:
    c.setFillColor(PAPER)
    c.rect(0, 0, width, height, stroke=0, fill=1)
    c.setStrokeColor(NAVY)
    c.setLineWidth(4)
    c.rect(8 * mm, 8 * mm, width - 16 * mm, height - 16 * mm)
    c.setStrokeColor(GOLD)
    c.setLineWidth(1)
    c.rect(11 * mm, 11 * mm, width - 22 * mm, height - 22 * mm)
    c.setLineWidth(0.4)
    c.rect(12.2 * mm, 12.2 * mm, width - 24.4 * mm, height - 24.4 * mm)
    # Burchak bezaklari: oltin romb va ichkariga qaragan qisqa qavslar
    c.setFillColor(GOLD)
    c.setLineWidth(1.2)
    arm = 14 * mm
    for cx, cy, dx, dy in (
        (11 * mm, 11 * mm, 1, 1),
        (width - 11 * mm, 11 * mm, -1, 1),
        (11 * mm, height - 11 * mm, 1, -1),
        (width - 11 * mm, height - 11 * mm, -1, -1),
    ):
        _diamond(c, cx, cy, 2.6 * mm)
        ix, iy = cx + dx * 4.5 * mm, cy + dy * 4.5 * mm
        c.line(ix, iy, ix + dx * arm, iy)
        c.line(ix, iy, ix, iy + dy * arm)
        c.circle(ix + dx * arm, iy, 0.7 * mm, stroke=0, fill=1)
        c.circle(ix, iy + dy * arm, 0.7 * mm, stroke=0, fill=1)


def _divider(c: Canvas, x: float, y: float, half: float) -> None:
    c.setStrokeColor(GOLD)
    c.setFillColor(GOLD)
    c.setLineWidth(0.8)
    c.line(x - half, y, x - 4 * mm, y)
    c.line(x + 4 * mm, y, x + half, y)
    _diamond(c, x, y, 1.8 * mm)
    c.circle(x - half, y, 0.6 * mm, stroke=0, fill=1)
    c.circle(x + half, y, 0.6 * mm, stroke=0, fill=1)


def _seal(c: Canvas, x: float, y: float, year: int) -> None:
    """Oltin muhr: tasmalar, tishli halqa, ko'k markazda oq MLab belgisi va yil."""
    c.saveState()
    c.setFillColor(NAVY)
    for side in (-1, 1):  # tasmalar (uchlari kesilgan)
        p = c.beginPath()
        p.moveTo(x + side * 4 * mm, y - 6 * mm)
        p.lineTo(x + side * 12 * mm, y - 22 * mm)
        p.lineTo(x + side * 9 * mm, y - 20 * mm)
        p.lineTo(x + side * 7 * mm, y - 24 * mm)
        p.lineTo(x + side * 0.5 * mm, y - 8 * mm)
        p.close()
        c.drawPath(p, stroke=0, fill=1)
    teeth = 40
    p = c.beginPath()
    for i in range(teeth * 2):
        r = (15.5 if i % 2 == 0 else 14.2) * mm
        a = math.pi * i / teeth
        px, py = x + r * math.cos(a), y + r * math.sin(a)
        if i == 0:
            p.moveTo(px, py)
        else:
            p.lineTo(px, py)
    p.close()
    c.setFillColor(GOLD)
    c.drawPath(p, stroke=0, fill=1)
    c.setStrokeColor(GOLD_LIGHT)
    c.setLineWidth(0.6)
    c.circle(x, y, 12.6 * mm, stroke=1, fill=0)
    c.setFillColor(NAVY)
    c.circle(x, y, 11.6 * mm, stroke=0, fill=1)
    _mark(c, x - 6 * mm, y - 3.2 * mm, 12 * mm, WHITE, HexColor(LOGO_ACCENT))
    c.setFillColor(WHITE)
    c.setFont(BOLD, 7)
    c.drawCentredString(x, y - 7.6 * mm, str(year))
    c.setFont(BOLD, 6.5)
    c.drawCentredString(x, y + 6.2 * mm, PLATFORM.upper())
    c.restoreState()


def verify_path(cert: Certificate) -> str:
    return f"/verify/{cert.token}"


def lines(cert: Certificate) -> list[str]:
    """Sertifikat matni yuqoridan pastga (maket shu tartibda chizadi). Ball yo'q (#521)."""
    return [
        UNIVERSITY,
        DEPARTMENT,
        _("SERTIFIKAT"),
        _("kursni muvaffaqiyatli tamomlagani haqida"),
        _("Ushbu sertifikat"),
        cert.full_name,
        _(
            "«%(course)s» kursini %(platform)s platformasida muvaffaqiyatli "
            "tamomlagani uchun berildi."
        )
        % {"course": cert.course_title, "platform": PLATFORM},
        cert.instructor_name,
        _("Oʻqituvchi"),
        _("Berilgan sana: %(date)s") % {"date": localtime(cert.issued_at).strftime("%d.%m.%Y")},
        _("Raqam: %(number)s") % {"number": cert.number},
        _("Haqiqiyligini tekshirish"),
    ]


def render(cert: Certificate, verify_url: str) -> bytes:
    _fonts()
    buf = io.BytesIO()
    width, height = landscape(A4)
    cx = width / 2
    c = Canvas(buf, pagesize=(width, height))
    c.setTitle(f"{PLATFORM} — {cert.number}")
    c.setAuthor(UNIVERSITY)
    (
        university,
        department,
        title,
        subtitle,
        intro,
        name,
        body,
        teacher,
        teacher_role,
        date,
        number,
        qr_caption,
    ) = lines(cert)
    _frame(c, width, height)

    # Fon: markazda xira MLab belgisi
    faint = Color(NAVY.red, NAVY.green, NAVY.blue, alpha=0.05)
    _mark(c, cx - 50 * mm, height / 2 - 58 * mm, 100 * mm, faint, None)

    # Sarlavha qatori: chapda universitet, o'ngda MLab logotipi
    logo = 27 * mm
    top = height - 19 * mm - logo
    draw_university_logo(c, 22 * mm, top, logo)
    draw_logo(c, width - 22 * mm - logo, top, logo)
    head_width = width - 2 * (22 * mm + logo + 6 * mm)
    c.setFillColor(NAVY)
    _centred(c, university, cx, height - 28 * mm, SERIF_BOLD, 15, head_width)
    c.setFillColor(MUTED)
    _centred(c, department, cx, height - 35 * mm, REGULAR, 10.5, head_width)
    _divider(c, cx, height - 42 * mm, 62 * mm)

    # Sarlavha
    c.setFillColor(NAVY)
    c.setFont(SERIF_BOLD, 42)
    spacing = 7
    title_w = pdfmetrics.stringWidth(title, SERIF_BOLD, 42) + spacing * (len(title) - 1)
    c.drawString(cx - title_w / 2, height - 66 * mm, title, charSpace=spacing)
    c.setFillColor(GOLD)
    sub = subtitle.upper()
    c.setFont(BOLD, 10)
    sub_w = pdfmetrics.stringWidth(sub, BOLD, 10) + 1.6 * (len(sub) - 1)
    c.drawString(cx - sub_w / 2, height - 75 * mm, sub, charSpace=1.6)

    # Kimga
    c.setFillColor(MUTED)
    c.setFont(SERIF_ITALIC, 13)
    c.drawCentredString(cx, height - 91 * mm, intro)
    c.setFillColor(NAVY)
    name_size = _centred(c, name, cx, height - 105 * mm, SERIF_BOLD, 30, width - 70 * mm)
    line_half = min(pdfmetrics.stringWidth(name, SERIF_BOLD, name_size) / 2 + 12 * mm, 105 * mm)
    c.setStrokeColor(GOLD)
    c.setLineWidth(0.9)
    c.line(cx - line_half, height - 109.5 * mm, cx + line_half, height - 109.5 * mm)

    # Matn (kerak bo'lsa ikki qatorga bo'linadi)
    c.setFillColor(INK)
    # Muvozanatli bo'linish: qatorlar taxminan teng uzunlikda ("berildi." yolg'iz qolmasin)
    total = pdfmetrics.stringWidth(body, REGULAR, 12.5)
    rows = max(1, math.ceil(total / (200 * mm)))
    body_lines = simpleSplit(body, REGULAR, 12.5, total / rows + 15 * mm)
    for i, text in enumerate(body_lines[:3]):
        _centred(c, text, cx, height - 121 * mm - i * 6.5 * mm, REGULAR, 12.5, 220 * mm)

    # Pastki qism: chapda imzo va ma'lumot, markazda muhr, o'ngda QR
    left = 30 * mm
    c.setStrokeColor(INK)
    c.setLineWidth(0.6)
    c.line(left, 47 * mm, left + 68 * mm, 47 * mm)
    c.setFillColor(INK)
    teacher_size = _fit(teacher, BOLD, 11, 68 * mm)
    c.setFont(BOLD, teacher_size)
    c.drawString(left, 42 * mm, teacher)
    c.setFillColor(MUTED)
    c.setFont(REGULAR, 9)
    c.drawString(left, 37.5 * mm, teacher_role)
    c.setFillColor(INK)
    c.setFont(REGULAR, 9.5)
    c.drawString(left, 27 * mm, date)
    c.drawString(left, 22 * mm, number)

    _seal(c, cx, 44 * mm, localtime(cert.issued_at).year)

    qr_size = 30 * mm
    qr_x = width - 30 * mm - qr_size
    qr = QrCodeWidget(verify_url, barBorder=0)
    x1, y1, x2, y2 = qr.getBounds()
    drawing = Drawing(
        qr_size, qr_size, transform=[qr_size / (x2 - x1), 0, 0, qr_size / (y2 - y1), 0, 0]
    )
    drawing.add(qr)
    renderPDF.draw(drawing, c, qr_x, 24 * mm)
    c.setFillColor(MUTED)
    c.setFont(REGULAR, 8)
    c.drawCentredString(qr_x + qr_size / 2, 19.5 * mm, qr_caption)

    c.showPage()
    c.save()
    return buf.getvalue()
