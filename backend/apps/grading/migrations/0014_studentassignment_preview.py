"""AGR-10 (#649): `StudentAssignment.preview` — o'qituvchi lab'ni talaba kabi ko'rib chiqadi.

Xavfsizlik (migration-safety): `db_default=False` bilan ustun qo'shish PostgreSQL 11+ da faqat
metama'lumot (jadval qayta yozilmaydi, qisqa ACCESS EXCLUSIVE qulf). Trigger faqat
`preview = true` qatorlarda ishlaydi — mavjud yozuvlar va talaba oqimi tekshirilmaydi.

Invariant DB darajasida: `preview = true` yozuv faqat xodim rolidagi (instructor, admin,
super_admin) foydalanuvchida. CHECK boshqa jadvalga qaray olmaydi, shuning uchun trigger.
`FOR KEY SHARE` (FK tekshiruvi bilan bir xil) — `FOR SHARE` foydalanuvchi qatorini keyin
yangilaydigan ikki tranzaksiyada deadlock berishi mumkin edi (schema-reviewer). Keyinchalik rol
o'zgarsa yozuv qoladi, lekin rasmiy hisoblar preview yozuvlarini alohida filtr bilan chiqaradi.
`lock_timeout` — uzun tranzaksiya ortida navbatda turib butun jadvalni to'sib qo'ymasin.

Orqaga qaytarish: trigger, funksiya va ustun o'chiriladi. Preview yozuvlari bo'lsa teskari
migratsiya xato bilan to'xtaydi (aks holda ular oddiy talaba yozuviga aylanardi); ularni o'chirish —
ma'lumot o'chirish, egasining qarori.
"""

from django.db import migrations, models

FORWARD = """
CREATE FUNCTION grading_sa_preview_staff_only() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM 1 FROM accounts_user
        WHERE id = NEW.student_id AND role IN ('instructor', 'admin', 'super_admin')
        FOR KEY SHARE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'grading_studentassignment.preview: user % is not staff', NEW.student_id
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER grading_sa_preview_staff_only
BEFORE INSERT OR UPDATE OF preview, student_id ON grading_studentassignment
FOR EACH ROW WHEN (NEW.preview) EXECUTE FUNCTION grading_sa_preview_staff_only();
"""

REVERSE = """
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM grading_studentassignment WHERE preview) THEN
        RAISE EXCEPTION 'grading 0014 reverse: preview rows exist, delete them first (owner decision)';
    END IF;
END;
$$;
DROP TRIGGER IF EXISTS grading_sa_preview_staff_only ON grading_studentassignment;
DROP FUNCTION IF EXISTS grading_sa_preview_staff_only();
"""


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
        ("grading", "0013_assignment_ai_mode"),
    ]

    operations = [
        migrations.RunSQL("SET LOCAL lock_timeout = '5s'", migrations.RunSQL.noop),
        migrations.AddField(
            model_name="studentassignment",
            name="preview",
            field=models.BooleanField(
                db_default=False, default=False, verbose_name="ko'rib chiqish"
            ),
        ),
        migrations.RunSQL(FORWARD, REVERSE),
    ]
