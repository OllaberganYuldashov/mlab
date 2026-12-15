"""Baholash jurnali (GRD-04; I5-05, #304): guruh x topshiriqlar jadvali va Excel eksport.

Ustunlar — kursdagi topshiriqlar (`A01` amaliy; mustaqil qismi bo'lsa `A01:independent` alohida),
`topic` filtri bilan bitta mavzuniki. Katak — rasmiy eng yuqori ball (`final.py` bilan bir qoida:
baholangan, mashq emas, tushunish savollari javobi kutilmayotgan), holat va kechikish belgisi:

- `graded` — rasmiy ball bor (`late` — eng yuqori ball faqat kechikkan topshiruvda);
- `pending` — rasmiy ball yo'q, lekin topshiruv tekshirilmoqda yoki savol javobi kutilmoqda;
- `missing` — topshirilmagan.

Qator — guruhning tasdiqlangan a'zosi (FIO bo'yicha), 100 ballik natija (`final.compute_many`).
So'rovlar soni talabalar soniga bog'liq emas: a'zolar, topshiriqlar, kataklar + yakuniy natija.
Excel: foydalanuvchi matni (FIO, sarlavha) doim `write_string` — formula injection yo'q (ADR-0009).
"""

from __future__ import annotations

import io
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import xlsxwriter
from django.db.models import Count, Exists, Max, OuterRef, Q
from django.utils.translation import gettext as _

from apps.certificates import service as cert_service
from apps.grading import final
from apps.grading.models import (
    Assignment,
    AssignmentStep,
    StudentAssignment,
    SubmissionPolicy,
    SubmissionStatus,
    Understanding,
    WorkKind,
)
from apps.sections.models import Membership, Section

ROW_STATUSES = ("missing", "pending", "confirmed", "unconfirmed")
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@dataclass(frozen=True)
class Column:
    key: str
    assignment: str
    kind: str
    topic: str
    title: str


@dataclass(frozen=True)
class Cell:
    score: Decimal | None
    status: str
    late: bool


@dataclass(frozen=True)
class Row:
    student_id: int
    full_name: str
    hemis_id: str
    cells: dict[str, Cell]
    score: final.FinalScore
    certificate_warning: str | None = None  # GRD-07 (#560): `below_threshold`

    def matches(self, status: str | None) -> bool:
        if status is None:
            return True
        if status in ("missing", "pending"):
            return any(cell.status == status for cell in self.cells.values())
        confirmed = self.score.confirmed is not None
        return confirmed if status == "confirmed" else not confirmed


MISSING = Cell(score=None, status="missing", late=False)


def columns(section: Section, topic: str | None = None) -> list[Column]:
    assignments = Assignment.objects.filter(course_id=section.course_id)
    if topic:
        assignments = assignments.filter(topic_code=topic)
    rows = assignments.annotate(
        has_independent=Exists(
            AssignmentStep.objects.filter(assignment=OuterRef("pk"), kind=WorkKind.INDEPENDENT)
        )
    ).order_by("code")
    result: list[Column] = []
    for a in rows:
        result.append(Column(a.code, a.code, WorkKind.LAB, a.topic_code, a.title))
        if a.has_independent:
            result.append(
                Column(f"{a.code}:independent", a.code, WorkKind.INDEPENDENT, a.topic_code, a.title)
            )
    return result


def build(section: Section, *, topic: str | None = None, status: str | None = None) -> list[Row]:
    cols = columns(section, topic)
    members = list(
        Membership.objects.approved()
        .filter(section=section)
        .order_by("student__full_name", "student_id")
        .values_list("student_id", "student__full_name", "student__hemis_id")
    )
    ids = [m[0] for m in members]
    codes = {c.assignment for c in cols}
    cells: dict[tuple[int, str], Cell] = {}
    if ids and codes:
        official = (
            Q(submissions__status=SubmissionStatus.DONE)
            & ~Q(submissions__policy=SubmissionPolicy.PRACTICE)
            & ~Q(submissions__understanding=Understanding.PENDING)
        )
        waiting = Q(
            submissions__status__in=(SubmissionStatus.QUEUED, SubmissionStatus.RUNNING)
        ) | Q(submissions__understanding=Understanding.PENDING)
        aggregated = (
            StudentAssignment.objects.filter(
                student_id__in=ids,
                assignment__course_id=section.course_id,
                assignment__code__in=codes,
                preview=False,  # AGR-10: o'qituvchining ko'rib chiqishi jurnalga kirmaydi
            )
            .values("student_id", "assignment__code", "submissions__kind")
            .annotate(
                best=Max("submissions__final_score", filter=official),
                on_time=Max(
                    "submissions__final_score",
                    filter=official & Q(submissions__policy=SubmissionPolicy.ON_TIME),
                ),
                waiting=Count("submissions", filter=waiting),
            )
            .order_by()
        )
        for row in aggregated:
            kind = row["submissions__kind"]
            if kind is None:
                continue
            key = row["assignment__code"]
            if kind == WorkKind.INDEPENDENT:
                key = f"{key}:independent"
            best, on_time = row["best"], row["on_time"]
            if best is not None:
                cell = Cell(best, "graded", on_time is None or on_time < best)
            elif row["waiting"]:
                cell = Cell(None, "pending", False)
            else:
                continue
            cells[(row["student_id"], key)] = cell
    scores = final.compute_many(section.course, ids)
    warned = cert_service.below_threshold(section.course_id, ids) if ids else set()
    rows = [
        Row(
            student_id=sid,
            full_name=name,
            hemis_id=hemis,
            cells={c.key: cells.get((sid, c.key), MISSING) for c in cols},
            score=scores[sid],
            certificate_warning=cert_service.BELOW_THRESHOLD if sid in warned else None,
        )
        for sid, name, hemis in members
    ]
    return [row for row in rows if row.matches(status)]


def column_payload(col: Column) -> dict[str, Any]:
    return {
        "key": col.key,
        "assignment": col.assignment,
        "kind": col.kind,
        "topic": col.topic,
        "title": col.title,
    }


def row_payload(row: Row) -> dict[str, Any]:
    score = row.score
    return {
        "student": {"id": row.student_id, "full_name": row.full_name, "hemis_id": row.hemis_id},
        "cells": {
            key: {
                "score": None if cell.score is None else f"{cell.score:.2f}",
                "status": cell.status,
                "late": cell.late,
            }
            for key, cell in row.cells.items()
        },
        "components": {c.key: f"{c.points:.2f}" for c in score.components},
        "recommended": f"{score.recommended:.2f}",
        "total": f"{score.total:.2f}",
        "confirmed": score.confirmed is not None,
        "certificate_warning": row.certificate_warning,
    }


def to_xlsx(section: Section, cols: Sequence[Column], rows: Sequence[Row]) -> bytes:
    buf = io.BytesIO()
    book = xlsxwriter.Workbook(buf, {"in_memory": True})
    sheet = book.add_worksheet(_("Jurnal"))
    bold = book.add_format({"bold": True})
    number = book.add_format({"num_format": "0.00"})
    late = book.add_format({"num_format": "0.00", "font_color": "#9C5700"})
    sheet.write_string(0, 0, section.name, bold)
    component_titles = {
        "practical": _("Amaliy"),
        "independent": _("Mustaqil"),
        "knowledge": _("Bilim"),
        "activity": _("Faollik"),
    }
    header = [
        _("FIO"),
        _("Hemis ID"),
        *[
            f"{c.assignment} ({_('mustaqil')})" if c.kind == WorkKind.INDEPENDENT else c.assignment
            for c in cols
        ],
        *[component_titles[key] for key in final.ORDER],
        _("Tavsiya"),
        _("Jami"),
        _("Tasdiqlangan"),
    ]
    for col, title in enumerate(header):
        sheet.write_string(2, col, title, bold)
    for i, row in enumerate(rows, start=3):
        sheet.write_string(i, 0, row.full_name)
        sheet.write_string(i, 1, row.hemis_id)
        col = 2
        for c in cols:
            cell = row.cells[c.key]
            if cell.score is not None:
                sheet.write_number(i, col, float(cell.score), late if cell.late else number)
            elif cell.status == "pending":
                sheet.write_string(i, col, _("tekshirilmoqda"))
            col += 1
        points = {comp.key: comp.points for comp in row.score.components}
        for key in final.ORDER:
            sheet.write_number(i, col, float(points[key]), number)
            col += 1
        sheet.write_number(i, col, float(row.score.recommended), number)
        sheet.write_number(i, col + 1, float(row.score.total), number)
        confirmed = _("ha") if row.score.confirmed is not None else _("yo'q")
        sheet.write_string(i, col + 2, confirmed)
    sheet.set_column(0, 0, 32)
    sheet.set_column(1, 1, 14)
    sheet.freeze_panes(3, 2)
    book.close()
    return buf.getvalue()
