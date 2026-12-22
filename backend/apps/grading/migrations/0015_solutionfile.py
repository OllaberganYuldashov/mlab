"""AI-11 (#724): `SolutionFile` — namunaviy yechim shabloni (faqat serverda).

Yangi bo'sh jadval: mavjud jadvallar o'zgarmaydi. FK `grading_assignment` da qisqa SHARE ROW
EXCLUSIVE qulf oladi. To'ldirish — keyingi `import_content`. Orqaga qaytarish jadvalni o'chiradi;
ma'lumot yo'qolmaydi (manba — `content/`).
"""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("grading", "0014_studentassignment_preview"),
    ]

    operations = [
        migrations.CreateModel(
            name="SolutionFile",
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
                (
                    "level",
                    models.CharField(
                        blank=True,
                        choices=[
                            ("basic", "asosiy"),
                            ("medium", "o'rta"),
                            ("advanced", "ilg'or"),
                        ],
                        max_length=8,
                        verbose_name="daraja",
                    ),
                ),
                ("source", models.TextField(verbose_name="Python shabloni")),
                (
                    "assignment",
                    models.ForeignKey(
                        db_index=False,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="+",
                        to="grading.assignment",
                    ),
                ),
            ],
            options={
                "verbose_name": "namunaviy yechim",
                "verbose_name_plural": "namunaviy yechimlar",
                "constraints": [
                    models.UniqueConstraint(
                        fields=("assignment", "kind", "level"),
                        name="grading_solution_uniq",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(("kind__in", ["lab", "independent"])),
                        name="grading_solution_kind",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            ("level__in", ["", "basic", "medium", "advanced"])
                        ),
                        name="grading_solution_level",
                    ),
                ],
            },
        ),
    ]
