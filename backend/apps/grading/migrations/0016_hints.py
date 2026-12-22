"""LAB-13 (#722): qadam maslahatlari (`hints`, `example`) va ochilganlari (`HintUse`).

Xavfsizlik (migration-safety): `db_default` li va NULL ustunlar — faqat metama'lumot (jadval qayta
yozilmaydi), `lock_timeout` navbat hosil bo'lishining oldini oladi. Eski kod yangi ustunlarsiz ham
yoza oladi. Orqaga qaytarish: maslahat matni `content/` da qoladi, ochilganlar tarixi yo'qoladi.
"""

import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("grading", "0015_solutionfile"),
    ]

    operations = [
        migrations.RunSQL("SET LOCAL lock_timeout = '5s'", migrations.RunSQL.noop),
        migrations.AddField(
            model_name="assignmentstep",
            name="example",
            field=models.JSONField(
                blank=True, null=True, verbose_name="o'xshash namuna"
            ),
        ),
        migrations.AddField(
            model_name="assignmentstep",
            name="hints",
            field=models.JSONField(
                blank=True, db_default=[], default=list, verbose_name="maslahatlar"
            ),
        ),
        migrations.CreateModel(
            name="HintUse",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "kind",
                    models.CharField(
                        choices=[("lab", "amaliy"), ("independent", "mustaqil")],
                        max_length=12,
                        verbose_name="turi",
                    ),
                ),
                ("step_key", models.CharField(max_length=32, verbose_name="qadam")),
                ("level", models.PositiveSmallIntegerField(verbose_name="bosqich")),
                (
                    "errors_at",
                    models.PositiveIntegerField(
                        default=0, verbose_name="ochilgandagi xatolar"
                    ),
                ),
                (
                    "at",
                    models.DateTimeField(
                        default=django.utils.timezone.now, verbose_name="vaqt"
                    ),
                ),
                (
                    "student_assignment",
                    models.ForeignKey(
                        db_index=False,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="hint_uses",
                        to="grading.studentassignment",
                    ),
                ),
            ],
            options={
                "verbose_name": "ochilgan maslahat",
                "verbose_name_plural": "ochilgan maslahatlar",
                "constraints": [
                    models.UniqueConstraint(
                        fields=("student_assignment", "kind", "step_key", "level"),
                        name="grading_hint_use_uniq",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(("kind__in", ["lab", "independent"])),
                        name="grading_hint_use_kind",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(("level__gte", 1), ("level__lte", 3)),
                        name="grading_hint_use_level",
                    ),
                ],
            },
        ),
    ]
