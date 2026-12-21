from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models


class Migration(migrations.Migration):
    # #673: CONCURRENTLY — chat xabarlari yozilishi qulflanmaydi; tranzaksiyadan tashqarida.
    atomic = False

    dependencies = [
        ("chat", "0006_message_participants"),
    ]

    operations = [
        AddIndexConcurrently(
            model_name="chatmessage",
            index=models.Index(
                condition=models.Q(("scope", "direct")),
                fields=["section", "participants", "id"],
                name="chat_message_direct_thread",
            ),
        ),
    ]
