"""GAM-07 (#578): reyting maxfiyligi sozlamasi — yangi bo'sh jadval (mavjud jadvalga qulf yo'q).

Orqaga qaytarish: jadval o'chiriladi — barcha talabalar yana reytingda ko'rinadi (standart).
"""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0006_session_epoch"),
        ("gamification", "0003_badge"),
    ]

    operations = [
        migrations.CreateModel(
            name="GamificationSettings",
            fields=[
                (
                    "student",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        primary_key=True,
                        related_name="gamification_settings",
                        serialize=False,
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "hide_from_leaderboard",
                    models.BooleanField(
                        db_default=False,
                        default=False,
                        verbose_name="reytingdan yashirinish",
                    ),
                ),
                (
                    "updated_at",
                    models.DateTimeField(auto_now=True, verbose_name="yangilangan"),
                ),
            ],
            options={
                "verbose_name": "gamifikatsiya sozlamasi",
                "verbose_name_plural": "gamifikatsiya sozlamalari",
            },
        ),
    ]
