"""ACC-13 (#571): `Section.strict_sequence` — guruhda qat'iy ketma-ketlik (default o'chiq).

Naqsh `courses/0015` bilan bir xil: `db_default=False` bilan ustun qo'shish PostgreSQL 11+ da faqat
metama'lumot (jadval qayta yozilmaydi, qisqa ACCESS EXCLUSIVE qulf, `lock_timeout` bilan). Mavjud
guruhlar `false` — xatti-harakat o'zgarmaydi. Orqaga qaytarish: ustun o'chiriladi (yo'qoladigan
narsa — faqat shu sozlama).
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("sections", "0007_window_index_deadline_code"),
    ]

    operations = [
        migrations.RunSQL("SET LOCAL lock_timeout = '5s'", migrations.RunSQL.noop),
        migrations.AddField(
            model_name="section",
            name="strict_sequence",
            field=models.BooleanField(
                db_default=False, default=False, verbose_name="qat'iy ketma-ketlik"
            ),
        ),
    ]
