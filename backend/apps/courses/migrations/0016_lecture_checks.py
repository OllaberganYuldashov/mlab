"""LAB-14 (#723): `LectureStep.predict` va `LectureCheck`.

Xavfsizlik (migration-safety): NULL ustun — faqat metama'lumot; CHECK kichik jadvalni (bir necha yuz
ma'ruza qadami) bir marta o'qiydi; yangi jadval bo'sh. `lock_timeout` navbat hosil bo'lishining
oldini oladi, eski kod yangi ustunsiz ham yoza oladi. Orqaga qaytarish: taxmin bloklari `content/`
da qoladi, talabalarning birinchi javoblari yo'qoladi (baholanmaydi).
"""

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("courses", "0015_quizattempt_preview"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunSQL("SET LOCAL lock_timeout = '5s'", migrations.RunSQL.noop),
        migrations.CreateModel(
            name="LectureCheck",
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
                    "question_key",
                    models.CharField(max_length=32, verbose_name="savol kaliti"),
                ),
                (
                    "chosen",
                    models.PositiveSmallIntegerField(verbose_name="tanlangan variant"),
                ),
                ("correct", models.BooleanField(verbose_name="to'g'ri")),
                (
                    "at",
                    models.DateTimeField(
                        default=django.utils.timezone.now, verbose_name="vaqt"
                    ),
                ),
            ],
            options={
                "verbose_name": "ma'ruza savoliga javob",
                "verbose_name_plural": "ma'ruza savollariga javoblar",
            },
        ),
        migrations.AddField(
            model_name="lecturestep",
            name="predict",
            field=models.JSONField(blank=True, null=True, verbose_name="taxmin bloki"),
        ),
        migrations.AddConstraint(
            model_name="lecturestep",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("question__isnull", True),
                    ("predict__isnull", True),
                    _connector="OR",
                ),
                name="courses_step_one_check",
            ),
        ),
        migrations.AddField(
            model_name="lecturecheck",
            name="student",
            field=models.ForeignKey(
                db_index=False,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="lecture_checks",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="lecturecheck",
            name="topic",
            field=models.ForeignKey(
                db_index=False,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="courses.topic",
            ),
        ),
        migrations.AddIndex(
            model_name="lecturecheck",
            index=models.Index(fields=["topic"], name="courses_lecture_check_topic"),
        ),
        migrations.AddConstraint(
            model_name="lecturecheck",
            constraint=models.UniqueConstraint(
                fields=("student", "topic", "question_key"),
                name="courses_lecture_check_uniq",
            ),
        ),
        migrations.AddConstraint(
            model_name="lecturecheck",
            constraint=models.CheckConstraint(
                condition=models.Q(("question_key__regex", "^[0-9a-f]{32}$")),
                name="courses_lecture_check_key",
            ),
        ),
        migrations.AddConstraint(
            model_name="lecturecheck",
            constraint=models.CheckConstraint(
                condition=models.Q(("chosen__lte", 5)),
                name="courses_lecture_check_chosen",
            ),
        ),
    ]
