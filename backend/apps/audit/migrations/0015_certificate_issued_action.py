"""GRD-05, ADM-02 (#747): `certificate_issued` audit harakati.

CHECK kengaytirish 0008 naqshida: NOT VALID + alohida VALIDATE (katta jadvalda uzoq qulf yo'q).
Orqaga qaytarish — no-op: eski (torroq) CHECK yangi harakatli yozuvlar bilan qo'yilmaydi, audit
yozuvlari esa o'chirilmaydi (append-only).
"""

from django.conf import settings
from django.db import migrations, models

_CHOICES = [
    ("login", "Kirish"),
    ("login_failed", "Muvaffaqiyatsiz kirish"),
    ("logout", "Chiqish"),
    ("role_changed", "Rol o'zgardi"),
    ("user_active_changed", "Akkaunt faolligi o'zgardi"),
    ("password_reset", "Parol tiklandi"),
    ("password_changed", "Parol almashtirildi"),
    ("instructor_created", "O'qituvchi akkaunti yaratildi"),
    ("student_limit_changed", "Talaba limiti o'zgardi"),
    ("grade_changed", "Baho o'zgardi"),
    ("access_window_changed", "Kirish oynasi o'zgardi"),
    ("section_created", "Guruh yaratildi"),
    ("section_updated", "Guruh o'zgartirildi"),
    ("join_token_rotated", "Qo'shilish havolasi yangilandi"),
    ("join_token_disabled", "Qo'shilish havolasi o'chirildi"),
    ("membership_approved", "A'zolik tasdiqlandi"),
    ("membership_rejected", "A'zolik rad etildi"),
    ("membership_moved", "Talaba boshqa guruhga o'tkazildi"),
    ("membership_removed", "Talaba guruhdan chiqarildi"),
    ("section_settings_changed", "Guruh sozlamalari o'zgardi"),
    ("deadline_changed", "Topshirish muddati o'zgardi"),
    ("content_edited", "Kontent admin'da tuzatildi"),
    ("level_changed", "Topshiriq darajasi o'zgardi"),
    ("chat_message_deleted", "Chat xabari o'chirildi"),
    ("integrity_note_saved", "Halollik izohi saqlandi"),
    ("integrity_note_deleted", "Halollik izohi o'chirildi"),
    ("announcement_created", "E'lon yaratildi"),
    ("announcement_updated", "E'lon tahrirlandi"),
    ("announcement_deleted", "E'lon o'chirildi"),
    ("direction_created", "Yo'nalish yaratildi"),
    ("direction_updated", "Yo'nalish tahrirlandi"),
    ("direction_deleted", "Yo'nalish o'chirildi"),
    ("profile_contact_changed", "Profil email/telefoni o'zgardi"),
    ("certificate_revoked", "Sertifikat bekor qilindi"),
    ("certificate_issued", "Sertifikat berildi"),
    ("submission_regraded", "Topshiriq qayta baholashga qo'yildi"),
    ("session_replaced_proctored", "Nazorat oynasida boshqa sessiyalar yopildi"),
]
_VALUES = [code for code, _ in _CHOICES]
_SQL_VALUES = ", ".join(f"'{code}'" for code in _VALUES)


class Migration(migrations.Migration):
    atomic = False

    dependencies = [
        ("audit", "0014_session_replaced_proctored_action"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.RemoveConstraint(
                    model_name="auditlog",
                    name="audit_auditlog_action_valid",
                ),
                migrations.AlterField(
                    model_name="auditlog",
                    name="action",
                    field=models.CharField(
                        choices=_CHOICES,
                        max_length=32,
                        verbose_name="harakat",
                    ),
                ),
                migrations.AddConstraint(
                    model_name="auditlog",
                    constraint=models.CheckConstraint(
                        condition=models.Q(("action__in", _VALUES)),
                        name="audit_auditlog_action_valid",
                    ),
                ),
            ],
            database_operations=[
                migrations.RunSQL(
                    "ALTER TABLE audit_auditlog DROP CONSTRAINT audit_auditlog_action_valid; "
                    "ALTER TABLE audit_auditlog ADD CONSTRAINT audit_auditlog_action_valid "
                    f"CHECK (action IN ({_SQL_VALUES})) NOT VALID;",
                    reverse_sql=migrations.RunSQL.noop,
                ),
                migrations.RunSQL(
                    "ALTER TABLE audit_auditlog VALIDATE CONSTRAINT audit_auditlog_action_valid;",
                    reverse_sql=migrations.RunSQL.noop,
                ),
            ],
        ),
    ]
