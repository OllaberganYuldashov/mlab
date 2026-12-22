"""AI-11 (#724): `TutorRequest.leak_score` va `leak_blocked`.

Xavfsizlik (migration-safety): NULL ustun va `db_default=False` ustun PostgreSQL 11+ da faqat
metama'lumot. CHECK jadvalni bir marta o'qiydi — jadval kichik (saqlash muddati 6 oy,
`AI_RETENTION_DAYS`), `lock_timeout` esa navbat hosil bo'lishining oldini oladi. Eski kod yangi
ustunlarsiz ham yoza oladi. Orqaga qaytarish ustunlarni o'chiradi (ko'rsatkichlar yo'qoladi).
"""

from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("courses", "0015_quizattempt_preview"),
        ("sections", "0008_section_strict_sequence"),
        ("tutor", "0001_requests_and_quota"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunSQL("SET LOCAL lock_timeout = '5s'", migrations.RunSQL.noop),
        migrations.AddField(
            model_name="tutorrequest",
            name="leak_blocked",
            field=models.BooleanField(
                db_default=False, default=False, verbose_name="javob to'silgan"
            ),
        ),
        migrations.AddField(
            model_name="tutorrequest",
            name="leak_score",
            field=models.DecimalField(
                blank=True,
                decimal_places=3,
                max_digits=4,
                null=True,
                verbose_name="yechimga o'xshashlik",
            ),
        ),
        migrations.AddConstraint(
            model_name="tutorrequest",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("leak_score__isnull", True),
                    models.Q(("leak_score__gte", 0), ("leak_score__lte", 1)),
                    _connector="OR",
                ),
                name="tutor_request_leak_score",
            ),
        ),
    ]
