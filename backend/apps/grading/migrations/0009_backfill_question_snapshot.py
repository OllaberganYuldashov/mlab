"""AGR-05 (#409): mavjud urinishlarga savollar nusxasini to'ldirish.

Alohida migratsiya (sxema qulfi backfill davomida ushlanmasin), partiyalab va `atomic = False`.
Indeksi variant chegarasidan chiqqan yozuv o'tkazib yuboriladi — kod uni nusxasiz deb ko'radi.
Orqaga: no-op (ustun 0008 ni qaytarganda o'chadi).
"""

from __future__ import annotations

from typing import Any

from django.db import migrations

BATCH = 500


def forwards(apps: Any, schema_editor: Any) -> None:
    submission = apps.get_model("grading", "Submission")
    last = 0
    while True:
        rows = list(
            submission.objects.filter(
                pk__gt=last, questions__isnull=False, question_snapshot__isnull=True
            )
            .select_related("student_assignment__variant")
            .order_by("pk")[:BATCH]
        )
        if not rows:
            return
        last = rows[-1].pk
        changed = []
        for row in rows:
            pool = row.student_assignment.variant.questions
            if not isinstance(row.questions, list) or not all(
                type(i) is int and 0 <= i < len(pool) for i in row.questions
            ):
                continue
            row.question_snapshot = [
                {"text": pool[i]["text"], "options": pool[i]["options"], "answer": pool[i]["answer"]}
                for i in row.questions
            ]
            changed.append(row)
        submission.objects.bulk_update(changed, ["question_snapshot"])


class Migration(migrations.Migration):
    atomic = False

    dependencies = [("grading", "0008_question_snapshot")]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
