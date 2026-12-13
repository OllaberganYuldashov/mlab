# CNT-12 (#570): ma'ruza progressi jadvali — yangi jadval, orqaga qaytariladi (DROP TABLE).

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("courses", "0013_indexes_416"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="LectureProgress",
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
                    "max_step",
                    models.PositiveSmallIntegerField(
                        default=0, verbose_name="eng katta qadam"
                    ),
                ),
                (
                    "completed_at",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="tugatilgan"
                    ),
                ),
                (
                    "updated_at",
                    models.DateTimeField(auto_now=True, verbose_name="yangilangan"),
                ),
                (
                    "student",
                    models.ForeignKey(
                        db_index=False,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="lecture_progress",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "topic",
                    models.ForeignKey(
                        db_index=False,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="courses.topic",
                    ),
                ),
            ],
            options={
                "verbose_name": "ma'ruza progressi",
                "verbose_name_plural": "ma'ruza progresslari",
                "indexes": [
                    models.Index(
                        fields=["topic"], name="courses_lecture_progress_topic"
                    )
                ],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("student", "topic"),
                        name="courses_lecture_progress_uniq",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(("max_step__gte", 0)),
                        name="courses_lecture_progress_step",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            ("completed_at__isnull", True),
                            ("max_step__gte", 1),
                            _connector="OR",
                        ),
                        name="courses_lecture_progress_done",
                    ),
                ],
            },
        ),
    ]
