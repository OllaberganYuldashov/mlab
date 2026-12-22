"""AI-12 (#725): `TutorBudget` — ustoz "yuraklari".

Yangi bo'sh jadval, mavjud jadvallar o'zgarmaydi; qator birinchi savolda yaratiladi (to'la zaxira
bilan). Orqaga qaytarish jadvalni o'chiradi: zaxira yo'qoladi, tarix emas.
"""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0006_session_epoch"),
        ("tutor", "0002_tutorrequest_leak"),
    ]

    operations = [
        migrations.CreateModel(
            name="TutorBudget",
            fields=[
                (
                    "student",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        primary_key=True,
                        related_name="+",
                        serialize=False,
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "tokens",
                    models.DecimalField(
                        decimal_places=2, max_digits=5, verbose_name="yuraklar"
                    ),
                ),
                ("updated_at", models.DateTimeField(verbose_name="yangilangan")),
            ],
            options={
                "verbose_name": "AI yuraklari",
                "verbose_name_plural": "AI yuraklari",
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(("tokens__gte", 0)),
                        name="tutor_budget_tokens",
                    )
                ],
            },
        ),
    ]
