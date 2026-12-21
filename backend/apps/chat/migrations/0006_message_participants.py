"""#673 (COM-08): `ChatMessage.participants` — shaxsiy suhbat kaliti SQL'da guruhlanishi uchun.

Tartib (migration-safety): 1) ustun `db_default=""` bilan — PostgreSQL 11+ jadvalni qayta
yozmaydi; 2) eski shaxsiy xabarlar bitta `UPDATE` bilan to'ldiriladi (muallif + qabul
qiluvchilar, o'sish tartibida — `participants_key()` bilan bir xil); 3) CHECK cheklovi.
Indeks — keyingi migratsiyada CONCURRENTLY. Orqaga: ustun va cheklov olib tashlanadi
(backfill'ni qaytarish shart emas — ustun bilan birga ketadi).
"""

from typing import Any

from django.db import migrations, models


def backfill(apps: Any, schema_editor: Any) -> None:
    message = apps.get_model("chat", "ChatMessage")._meta.db_table
    recipient = apps.get_model("chat", "ChatMessageRecipient")._meta.db_table
    q = schema_editor.quote_name
    schema_editor.execute(
        f"""
        UPDATE {q(message)} AS m SET participants = (
            SELECT string_agg(x.uid::text, ',' ORDER BY x.uid)
            FROM (
                SELECT m.author_id AS uid
                UNION
                SELECT r.user_id FROM {q(recipient)} AS r WHERE r.message_id = m.id
            ) AS x
        )
        WHERE m.scope = 'direct' AND m.participants = ''
        """  # noqa: S608 — jadval nomlari model meta'sidan, foydalanuvchi kiritmasi yo'q
    )


class Migration(migrations.Migration):
    dependencies = [
        ("chat", "0005_thread_state_hidden"),
    ]

    operations = [
        migrations.AddField(
            model_name="chatmessage",
            name="participants",
            field=models.CharField(
                blank=True,
                db_default="",
                default="",
                editable=False,
                max_length=561,
                verbose_name="ishtirokchilar",
            ),
        ),
        migrations.RunPython(backfill, migrations.RunPython.noop, elidable=True),
        migrations.AddConstraint(
            model_name="chatmessage",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    models.Q(
                        ("scope", "direct"),
                        models.Q(("participants", ""), _negated=True),
                    ),
                    models.Q(
                        models.Q(("scope", "direct"), _negated=True),
                        ("participants", ""),
                    ),
                    _connector="OR",
                ),
                name="chat_message_direct_participants",
            ),
        ),
    ]
