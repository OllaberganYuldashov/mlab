"""LAB-13 (#765): `ExampleUnlock` — xatolar orqali ochilgan o'xshash namuna.

Xavfsizlik (migration-safety): faqat yangi bo'sh jadval. FK `grading_studentassignment` da qisqa qulf
oladi, `lock_timeout` navbat hosil bo'lishining oldini oladi. FK indeksini unikal cheklov prefiksi
qoplaydi. Eski kod jadvalni bilmaydi va ishlayveradi. Orqaga qaytarish: jadval o'chadi, ochilgan
namunalar tarixi yo'qoladi (baholarga ta'siri yo'q).
"""

import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("grading", "0017_step_tutor_notes"),
    ]

    operations = [
        migrations.RunSQL("SET LOCAL lock_timeout = '5s'", migrations.RunSQL.noop),
        migrations.CreateModel(
            name="ExampleUnlock",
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
                        related_name="example_unlocks",
                        to="grading.studentassignment",
                    ),
                ),
            ],
            options={
                "verbose_name": "ochilgan namuna",
                "verbose_name_plural": "ochilgan namunalar",
                "constraints": [
                    models.UniqueConstraint(
                        fields=("student_assignment", "kind", "step_key"),
                        name="grading_example_unlock_uniq",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(("kind__in", ["lab", "independent"])),
                        name="grading_example_unlock_kind",
                    ),
                ],
            },
        ),
    ]
