"""GAM-03 (#577): nishonlar jadvali — yangi bo'sh jadval (mavjud jadvalga qulf yo'q).

Orqaga qaytarish: jadval o'chiriladi (nishonlar `backfill_xp` bilan XP ledger'idan qayta tiklanadi;
100% natija nishonlari — urinishlardan).
"""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("gamification", "0002_append_only_trigger"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Badge",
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
                    "code",
                    models.CharField(
                        choices=[
                            ("first_lab", "Birinchi laboratoriya"),
                            ("perfect_lab", "100 ball"),
                            ("perfect_quiz", "A'lo test"),
                            ("five_lectures", "Beshta ma'ruza"),
                            ("first_independent", "Mustaqil qadam"),
                            ("streak_3_weeks", "Uch hafta ketma-ket"),
                        ],
                        max_length=32,
                        verbose_name="nishon",
                    ),
                ),
                ("awarded_at", models.DateTimeField(verbose_name="berilgan")),
                (
                    "student",
                    models.ForeignKey(
                        db_index=False,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="badges",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "nishon",
                "verbose_name_plural": "nishonlar",
                "constraints": [
                    models.UniqueConstraint(
                        fields=("student", "code"), name="gamification_badge_once"
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            (
                                "code__in",
                                [
                                    "first_lab",
                                    "perfect_lab",
                                    "perfect_quiz",
                                    "five_lectures",
                                    "first_independent",
                                    "streak_3_weeks",
                                ],
                            )
                        ),
                        name="gamification_badge_code",
                    ),
                ],
            },
        ),
    ]
