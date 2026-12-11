"""GRD-07 (#560): talaba + kurs uchun faqat bitta faol sertifikat (qisman unikal).

Xavfsizlik (migration-safety): jadval kichik (har talabaga ko'pi bilan bir nechta qator) —
oddiy `CREATE INDEX` qisqa SHARE qulfi bilan, `CONCURRENTLY` shart emas. Tartib: avval yangi
indeks va qisman unikal cheklov, keyin eski to'liq unikal — oraliqda ham bitta faol kafolatlangan.
Orqaga qaytarish: bir talaba + kurs uchun 2 ta sertifikat (bekor qilingan + yangi) bo'lsa, eski
to'liq unikal cheklov qaytmaydi — tushunarli xato bilan to'xtaydi (ma'lumot o'chirilmaydi).
"""

from typing import Any

from django.conf import settings
from django.db import migrations, models
from django.db.models import Count


def _forbid_duplicates_on_reverse(apps: Any, schema_editor: Any) -> None:
    certificate = apps.get_model("certificates", "Certificate")
    dupes = (
        certificate.objects.values("student_id", "course_id")
        .annotate(n=Count("id"))
        .filter(n__gt=1)
        .count()
    )
    if dupes:
        raise RuntimeError(
            f"{dupes} ta talaba + kurs uchun qayta berilgan sertifikat bor: to'liq unikal "
            "cheklovni qaytarib bo'lmaydi. Avval ma'lumotni qo'lda ko'rib chiqing (o'chirilmaydi)."
        )


class Migration(migrations.Migration):
    dependencies = [
        ("certificates", "0001_initial"),
        ("courses", "0013_indexes_416"),
        ("sections", "0007_window_index_deadline_code"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddIndex(
            model_name="certificate",
            index=models.Index(fields=["student", "course"], name="cert_student_course_idx"),
        ),
        migrations.AddConstraint(
            model_name="certificate",
            constraint=models.UniqueConstraint(
                condition=models.Q(("revoked_at__isnull", True)),
                fields=("student", "course"),
                name="certificates_certificate_active_uniq",
            ),
        ),
        migrations.RemoveConstraint(
            model_name="certificate",
            name="certificates_certificate_student_course_uniq",
        ),
        # Orqaga qaytishda birinchi bajariladi (amallar teskari tartibda).
        migrations.RunPython(migrations.RunPython.noop, _forbid_duplicates_on_reverse),
    ]
