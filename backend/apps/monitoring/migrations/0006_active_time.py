"""MON-11 (#726): `ActiveTime` — talabaning kunlik faol vaqti.

Xavfsizlik (migration-safety): yangi bo'sh jadval; FK'lar uchun `accounts`, `sections` va `courses`
jadvallari qisqa qulflanadi — `lock_timeout` navbat hosil bo'lishining oldini oladi. Orqaga
qaytarish jadvalni o'chiradi (yig'ilgan faol vaqt yo'qoladi, boshqa ma'lumotga ta'siri yo'q).
"""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("courses", "0015_quizattempt_preview"),
        ("monitoring", "0005_student_presence"),
        ("sections", "0008_section_strict_sequence"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunSQL("SET LOCAL lock_timeout = '5s'", migrations.RunSQL.noop),
        migrations.CreateModel(
            name="ActiveTime",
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
                        choices=[
                            ("lecture", "Ma'ruza"),
                            ("lab", "Laboratoriya"),
                            ("quiz", "Test"),
                            ("other", "Boshqa sahifa"),
                        ],
                        max_length=8,
                        verbose_name="faoliyat",
                    ),
                ),
                ("day", models.DateField(verbose_name="kun (Asia/Tashkent)")),
                ("seconds", models.PositiveIntegerField(verbose_name="faol vaqt, s")),
                (
                    "section",
                    models.ForeignKey(
                        db_index=False,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="sections.section",
                    ),
                ),
                (
                    "student",
                    models.ForeignKey(
                        db_index=False,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="active_times",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "topic",
                    models.ForeignKey(
                        blank=True,
                        db_index=False,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="courses.topic",
                    ),
                ),
            ],
            options={
                "verbose_name": "faol vaqt",
                "verbose_name_plural": "faol vaqtlar",
                "indexes": [
                    models.Index(
                        fields=["section", "topic"], name="monitoring_active_section"
                    ),
                    models.Index(fields=["topic"], name="monitoring_active_topic_ix"),
                    models.Index(fields=["day"], name="monitoring_active_day"),
                ],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("student", "day", "section", "topic", "kind"),
                        name="monitoring_active_uniq",
                        nulls_distinct=False,
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            ("kind__in", ["lecture", "lab", "quiz", "other"])
                        ),
                        name="monitoring_active_kind",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            ("kind", "other"), ("topic__isnull", False), _connector="OR"
                        ),
                        name="monitoring_active_topic",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(("seconds__gt", 0), ("seconds__lte", 86400)),
                        name="monitoring_active_seconds",
                    ),
                ],
            },
        ),
    ]
