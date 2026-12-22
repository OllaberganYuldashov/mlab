"""AI-10 (#728): `AssignmentStep.tutor` — o'qituvchi eslatmasi (faqat AI provayderi uchun).

Xavfsizlik (migration-safety): NULL ustun — faqat metama'lumot, `lock_timeout` navbat hosil
bo'lishining oldini oladi; eski kod yangi ustunsiz ham yoza oladi. Orqaga qaytarish: matn yopiq
repoda qoladi, keyingi `import_content` uni qayta yozadi.
"""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("grading", "0016_hints"),
    ]

    operations = [
        migrations.RunSQL("SET LOCAL lock_timeout = '5s'", migrations.RunSQL.noop),
        migrations.AddField(
            model_name="assignmentstep",
            name="tutor",
            field=models.JSONField(
                blank=True, null=True, verbose_name="ustoz eslatmasi"
            ),
        ),
    ]
