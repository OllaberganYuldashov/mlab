# MON-09 (#569): onlayn holat jadvali — yangi jadval, orqaga qaytariladi (DROP TABLE).

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0005_profile"),
        ("courses", "0013_indexes_416"),
        ("monitoring", "0004_activity_events"),
    ]

    operations = [
        migrations.CreateModel(
            name="StudentPresence",
            fields=[
                (
                    "student",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        primary_key=True,
                        related_name="presence",
                        serialize=False,
                        to=settings.AUTH_USER_MODEL,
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
                (
                    "step",
                    models.CharField(
                        blank=True, default="", max_length=32, verbose_name="qadam"
                    ),
                ),
                (
                    "path",
                    models.CharField(
                        blank=True, default="", max_length=200, verbose_name="sahifa"
                    ),
                ),
                ("last_seen", models.DateTimeField(verbose_name="oxirgi heartbeat")),
                (
                    "topic",
                    models.ForeignKey(
                        blank=True,
                        db_index=False,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="+",
                        to="courses.topic",
                    ),
                ),
            ],
            options={
                "verbose_name": "onlayn holat",
                "verbose_name_plural": "onlayn holatlar",
                "indexes": [
                    models.Index(fields=["topic"], name="monitoring_presence_topic_ix")
                ],
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            ("kind__in", ["lecture", "lab", "quiz", "other"])
                        ),
                        name="monitoring_presence_kind",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            ("kind", "other"), ("topic__isnull", False), _connector="OR"
                        ),
                        name="monitoring_presence_topic",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            ("path", ""), ("path__startswith", "/"), _connector="OR"
                        ),
                        name="monitoring_presence_path",
                    ),
                ],
            },
        ),
    ]
