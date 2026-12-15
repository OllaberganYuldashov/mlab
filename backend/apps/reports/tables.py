"""O'qituvchi hisobotlari (RPT-01; I5-10, #309): ma'lumot jadvallari formatdan alohida.

Hisobot — `Table` lar ro'yxati (varaq nomi, sarlavha, qatorlar). Excel (`to_xlsx`) va keyin PDF
(RPT-02, #310) bir xil jadvallardan chiziladi. Manbalar: 100 ballik natija (`grading.final`),
jurnal kataklari (`grading.gradebook`), faollik qismlari (`grading.activity`), mavzu testlari.
Foydalanuvchi matni (FIO, sarlavha) Excel'da doim `write_string` — formula injection yo'q
(ADR-0009).
"""

from __future__ import annotations

import io
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction

import xlsxwriter
from django.db.models import Count, Max
from django.utils.translation import gettext as _

from apps.courses.models import QuizAttempt
from apps.grading import final, gradebook
from apps.grading.activity import Activity, activity_many
from apps.grading.models import WorkKind
from apps.sections.models import Section

Value = str | Decimal | int | None
XLSX_TYPE = gradebook.XLSX_TYPE
CENT = Decimal("0.01")


@dataclass(frozen=True)
class Table:
    title: str
    header: Sequence[str]
    rows: Sequence[Sequence[Value]]


def _percent(value: Fraction | None) -> Decimal | None:
    if value is None:
        return None
    return (Decimal(value.numerator) * 100 / Decimal(value.denominator)).quantize(CENT)


def _component_titles() -> dict[str, str]:
    return {
        "practical": _("Amaliy"),
        "independent": _("Mustaqil"),
        "knowledge": _("Bilim"),
        "activity": _("Faollik"),
    }


def _status_titles() -> dict[str, str]:
    return {
        "graded": _("baholangan"),
        "pending": _("tekshirilmoqda"),
        "missing": _("topshirilmagan"),
    }


def _yes_no(flag: bool) -> str:
    return _("ha") if flag else _("yo'q")


def _column_title(col: gradebook.Column) -> str:
    if col.kind == WorkKind.INDEPENDENT:
        return f"{col.assignment} ({_('mustaqil')})"
    return col.assignment


def _component_row(title: str, c: final.Component) -> list[Value]:
    return [title, c.weight, c.percent, c.points]


def _activity_row(parts: Activity) -> list[Value]:
    return [
        _percent(parts.attendance),
        _percent(parts.on_time),
        _percent(parts.regularity),
        _percent(parts.ratio),
    ]


def _activity_header() -> list[str]:
    return [_("Qatnashish, %"), _("Muddatida, %"), _("Muntazamlik, %"), _("Faollik, %")]


def group_report(section: Section) -> list[Table]:
    cols = gradebook.columns(section)
    rows = gradebook.build(section)
    activity = activity_many(section.course, [r.student_id for r in rows])
    titles = _component_titles()
    results = Table(
        _("Natijalar"),
        [
            _("FIO"),
            _("Hemis ID"),
            *[titles[k] for k in final.ORDER],
            _("Tavsiya"),
            _("Jami"),
            _("Tasdiqlangan"),
        ],
        [
            [
                r.full_name,
                r.hemis_id,
                *[c.points for c in r.score.components],
                r.score.recommended,
                r.score.total,
                _yes_no(r.score.confirmed is not None),
            ]
            for r in rows
        ],
    )
    assignments = Table(
        _("Topshiriqlar"),
        [_("FIO"), *[_column_title(c) for c in cols], _("Topshirilgan")],
        [
            [
                r.full_name,
                *[
                    r.cells[c.key].score
                    if r.cells[c.key].score is not None
                    else _status_titles()[r.cells[c.key].status]
                    for c in cols
                ],
                f"{sum(1 for cell in r.cells.values() if cell.status != 'missing')}/{len(cols)}",
            ]
            for r in rows
        ],
    )
    activity_table = Table(
        _("Faollik"),
        [_("FIO"), *_activity_header()],
        [[r.full_name, *_activity_row(activity[r.student_id])] for r in rows],
    )
    return [results, assignments, activity_table]


def student_report(section: Section, student_id: int) -> list[Table] | None:
    """Talaba guruhning tasdiqlangan a'zosi bo'lmasa — None (view 404 qaytaradi)."""
    cols = gradebook.columns(section)
    row = next((r for r in gradebook.build(section) if r.student_id == student_id), None)
    if row is None:
        return None
    score = row.score
    titles = _component_titles()
    summary_rows: list[list[Value]] = [
        [_("FIO"), row.full_name, None, None],
        [_("Hemis ID"), row.hemis_id, None, None],
        [_("Guruh"), section.name, None, None],
        [None, None, None, None],
        [_("Komponent"), _("Vazn"), _("Foiz"), _("Ball")],
        *[_component_row(titles[c.key], c) for c in score.components],
        [_("Tavsiya"), None, None, score.recommended],
        [_("Jami"), None, None, score.total],
    ]
    if score.confirmed is not None:
        summary_rows.append([_("Tasdiqladi"), score.confirmed.confirmed_by, None, None])
        if score.confirmed.reason:
            summary_rows.append([_("Sabab"), score.confirmed.reason, None, None])
    statuses = _status_titles()
    assignments = Table(
        _("Topshiriqlar"),
        [_("Topshiriq"), _("Mavzu"), _("Nomi"), _("Ball"), _("Holat"), _("Kechikkan")],
        [
            [
                _column_title(c),
                c.topic,
                c.title,
                row.cells[c.key].score,
                statuses[row.cells[c.key].status],
                _yes_no(row.cells[c.key].late),
            ]
            for c in cols
        ],
    )
    quizzes = (
        QuizAttempt.objects.filter(
            student_id=student_id,
            topic__course=section.course,
            submitted_at__isnull=False,
            preview=False,  # AGR-10 (#650)
        )
        .values("topic__code", "topic__title")
        .annotate(best=Max("score"), total=Max("max_score"), attempts=Count("id"))
        .order_by("topic__code")
    )
    quiz_table = Table(
        _("Testlar"),
        [_("Mavzu"), _("Nomi"), _("Eng yaxshi ball"), _("Maksimal"), _("Urinishlar")],
        [
            [q["topic__code"], q["topic__title"], q["best"], q["total"], q["attempts"]]
            for q in quizzes
        ],
    )
    parts = activity_many(section.course, [student_id])[student_id]
    activity_table = Table(_("Faollik"), _activity_header(), [_activity_row(parts)])
    return [
        Table(_("Natija"), [_("Talaba hisoboti"), "", "", ""], summary_rows),
        assignments,
        quiz_table,
        activity_table,
    ]


def to_xlsx(tables: Sequence[Table]) -> bytes:
    buf = io.BytesIO()
    book = xlsxwriter.Workbook(buf, {"in_memory": True})
    bold = book.add_format({"bold": True})
    number = book.add_format({"num_format": "0.00"})
    for table in tables:
        sheet = book.add_worksheet(table.title[:31])
        for col, title in enumerate(table.header):
            sheet.write_string(0, col, title, bold)
        for i, values in enumerate(table.rows, start=1):
            for col, value in enumerate(values):
                if value is None:
                    continue
                if isinstance(value, Decimal):
                    sheet.write_number(i, col, float(value), number)
                elif isinstance(value, int):
                    sheet.write_number(i, col, value)
                else:
                    sheet.write_string(i, col, value)
        sheet.set_column(0, 0, 30)
        sheet.freeze_panes(1, 1)
    book.close()
    return buf.getvalue()
