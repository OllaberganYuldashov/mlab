"""O'qituvchi hisobotlari PDF formatida (RPT-02; I5-11, #310; ADR-0009).

`apps.reports.tables` yaratgan bir xil `Table` ro'yxatidan ReportLab `platypus` va Noto Sans
TTF shrifti bilan xotirada PDF chiziladi (diskka yozilmaydi). O'zbek lotin (`oʻ`, `gʻ` — U+02BB)
va kirill FIO'lar to'g'ri chiqadi; barcha matnlar `xml.sax.saxutils.escape` orqali o'tkaziladi.
"""

from __future__ import annotations

import io
from collections.abc import Sequence
from decimal import Decimal
from functools import cache
from pathlib import Path
from xml.sax.saxutils import escape

from django.conf import settings
from django.utils import timezone
from django.utils.timezone import localtime
from django.utils.translation import gettext as _
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer, TableStyle
from reportlab.platypus import Table as RLTable

from apps.reports.tables import Table, Value

PDF_TYPE = "application/pdf"
FONT_DIR = Path(settings.BASE_DIR) / "assets" / "fonts"
REGULAR = "NotoSans"
BOLD = "NotoSans-Bold"

PRIMARY = colors.HexColor("#1d4e89")
HEADER_BG = colors.HexColor("#e7f0fa")
STRIPE_BG = colors.HexColor("#f7f5f0")
GRID_COLOR = colors.HexColor("#cbd5e1")
TEXT_COLOR = colors.HexColor("#1f2933")
MUTED_COLOR = colors.HexColor("#52606d")

MAX_COLS_PER_CHUNK = 10


@cache
def _fonts() -> None:
    pdfmetrics.registerFont(TTFont(REGULAR, str(FONT_DIR / "NotoSans-Regular.ttf")))
    pdfmetrics.registerFont(TTFont(BOLD, str(FONT_DIR / "NotoSans-Bold.ttf")))


def _fmt(value: Value) -> str:
    if value is None:
        return ""
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    return str(value)


def _cell(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(text), style)


def _split_wide(table: Table) -> list[Table]:
    """Keng jadvallarni (masalan 15+ topshiriq) 1-ustunni saqlab bo'laklarga ajratadi."""
    ncols = len(table.header)
    if ncols <= MAX_COLS_PER_CHUNK + 1:
        return [table]
    chunks: list[Table] = []
    step = MAX_COLS_PER_CHUNK
    for start in range(1, ncols, step):
        end = min(start + step, ncols)
        part_num = len(chunks) + 1
        header = [table.header[0], *table.header[start:end]]
        rows = [[row[0], *row[start:end]] for row in table.rows]
        chunks.append(Table(f"{table.title} ({part_num})", header, rows))
    return chunks


def _col_widths(ncols: int, avail_width: float) -> list[float]:
    if ncols <= 1:
        return [avail_width]
    first = min(avail_width * 0.28, 60 * mm)
    rest = (avail_width - first) / (ncols - 1)
    return [first, *[rest] * (ncols - 1)]


def render_tables(
    title: str,
    report_tables: Sequence[Table],
    *,
    subtitle: str = "",
    landscape_page: bool = True,
) -> bytes:
    """`Table` lar ro'yxatidan xotirada PDF baytlarini yaratadi (ADR-0009)."""
    _fonts()
    buf = io.BytesIO()
    pagesize = landscape(A4) if landscape_page else A4
    margin = 14 * mm
    doc = SimpleDocTemplate(
        buf,
        pagesize=pagesize,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
        title=title,
        author="MLab",
    )
    avail_width = pagesize[0] - 2 * margin

    title_style = ParagraphStyle(
        "MlabTitle",
        fontName=BOLD,
        fontSize=14,
        leading=18,
        textColor=PRIMARY,
        spaceAfter=2 * mm,
    )
    meta_style = ParagraphStyle(
        "MlabMeta",
        fontName=REGULAR,
        fontSize=9,
        leading=12,
        textColor=MUTED_COLOR,
        spaceAfter=5 * mm,
    )
    section_style = ParagraphStyle(
        "MlabSection",
        fontName=BOLD,
        fontSize=11,
        leading=14,
        textColor=TEXT_COLOR,
        spaceBefore=4 * mm,
        spaceAfter=2 * mm,
    )
    head_cell = ParagraphStyle(
        "MlabHeadCell",
        fontName=BOLD,
        fontSize=8,
        leading=10,
        textColor=TEXT_COLOR,
    )
    body_cell = ParagraphStyle(
        "MlabBodyCell",
        fontName=REGULAR,
        fontSize=8,
        leading=10,
        textColor=TEXT_COLOR,
    )

    stamp = localtime(timezone.now()).strftime("%d.%m.%Y %H:%M")
    meta_line = f"MLab · {subtitle} · {stamp}" if subtitle else f"MLab · {stamp}"
    story: list[Flowable] = [
        Paragraph(escape(title), title_style),
        Paragraph(escape(meta_line), meta_style),
    ]

    for tbl in report_tables:
        for chunk in _split_wide(tbl):
            story.append(Paragraph(escape(chunk.title), section_style))
            if not chunk.header:
                continue
            ncols = len(chunk.header)
            data: list[list[Paragraph]] = [[_cell(str(h), head_cell) for h in chunk.header]]
            if chunk.rows:
                for row in chunk.rows:
                    padded = list(row) + [None] * max(0, ncols - len(row))
                    data.append([_cell(_fmt(v), body_cell) for v in padded[:ncols]])
            else:
                empty_row = [_cell(_("Ma'lumot yo'q"), body_cell)] + [
                    _cell("", body_cell) for _ in range(ncols - 1)
                ]
                data.append(empty_row)

            rl_table = RLTable(data, colWidths=_col_widths(ncols, avail_width), repeatRows=1)
            rl_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), HEADER_BG),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, STRIPE_BG]),
                        ("GRID", (0, 0), (-1, -1), 0.4, GRID_COLOR),
                        ("LINEBELOW", (0, 0), (-1, 0), 0.9, PRIMARY),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 4),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                        ("TOPPADDING", (0, 0), (-1, -1), 3),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ]
                )
            )
            story.append(rl_table)
            story.append(Spacer(1, 3 * mm))

    doc.build(story)
    return buf.getvalue()
