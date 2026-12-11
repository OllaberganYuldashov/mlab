from django.conf import settings
from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models


class Migration(migrations.Migration):
    # #555: CONCURRENTLY — jadval yozuvlari qulflanmaydi; tranzaksiyadan tashqarida bo'lishi shart.
    atomic = False

    dependencies = [
        ("labs", "0005_dataset_work_protect"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        AddIndexConcurrently(
            model_name="integritynote",
            index=models.Index(fields=["student"], name="labs_intnote_student_idx"),
        ),
        AddIndexConcurrently(
            model_name="integritynote",
            index=models.Index(fields=["author"], name="labs_intnote_author_idx"),
        ),
    ]
