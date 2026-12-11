from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models


class Migration(migrations.Migration):
    # #555: CONCURRENTLY — audit jurnali yozuvlari qulflanmaydi; tranzaksiyadan tashqarida.
    atomic = False

    dependencies = [
        ("audit", "0012_submission_regraded_action"),
    ]

    operations = [
        AddIndexConcurrently(
            model_name="auditlog",
            index=models.Index(fields=["action", "created_at"], name="audit_action_created_idx"),
        ),
    ]
