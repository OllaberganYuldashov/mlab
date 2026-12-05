"""CNT-06 (#409): mavjud test savollariga (QuizItem) savol nusxasini to'ldirish.

Alohida migratsiya, partiyalab va `atomic = False`. Orqaga: no-op (ustun 0010 bilan o'chadi).
"""

from __future__ import annotations

from typing import Any

from django.db import migrations

BATCH = 1000


def forwards(apps: Any, schema_editor: Any) -> None:
    item = apps.get_model("courses", "QuizItem")
    last = 0
    while True:
        rows = list(
            item.objects.filter(pk__gt=last, question_snapshot__isnull=True)
            .select_related("question")
            .order_by("pk")[:BATCH]
        )
        if not rows:
            return
        last = rows[-1].pk
        for row in rows:
            q = row.question
            row.question_snapshot = {"text": q.text, "options": q.options, "answer": q.answer}
        item.objects.bulk_update(rows, ["question_snapshot"])


class Migration(migrations.Migration):
    atomic = False

    dependencies = [("courses", "0010_question_snapshot")]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
