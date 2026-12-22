"""AI-10 (#728): `TutorRequest.step_key` va `help_level`.

Xavfsizlik (migration-safety): NULL ustun va `db_default=""` ustun PostgreSQL 11+ da faqat
metama'lumot. CHECK jadvalni bir marta o'qiydi — jadval kichik (saqlash muddati 6 oy,
`AI_RETENTION_DAYS`), `lock_timeout` esa navbat hosil bo'lishining oldini oladi. Eski kod yangi
ustunlarsiz ham yoza oladi. Orqaga qaytarish ustunlarni o'chiradi (daraja tarixi yo'qoladi).
"""

from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("courses", "0015_quizattempt_preview"),
        ("sections", "0008_section_strict_sequence"),
        ("tutor", "0003_tutorbudget"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunSQL("SET LOCAL lock_timeout = '5s'", migrations.RunSQL.noop),
        migrations.AddField(
            model_name="tutorrequest",
            name="help_level",
            field=models.PositiveSmallIntegerField(
                blank=True, null=True, verbose_name="yordam darajasi"
            ),
        ),
        migrations.AddField(
            model_name="tutorrequest",
            name="step_key",
            field=models.CharField(
                blank=True,
                db_default="",
                default="",
                max_length=32,
                verbose_name="qadam",
            ),
        ),
        migrations.AddConstraint(
            model_name="tutorrequest",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("help_level__isnull", True),
                    models.Q(("help_level__gte", 1), ("help_level__lte", 4)),
                    _connector="OR",
                ),
                name="tutor_request_help_level",
            ),
        ),
    ]
