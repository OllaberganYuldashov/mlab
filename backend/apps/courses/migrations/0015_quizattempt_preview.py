"""AGR-10 (#650): `QuizAttempt.preview` — o'qituvchi mavzu testini talaba kabi ishlaydi.

Naqsh `grading/0014` (#649) bilan bir xil. `db_default=False` bilan ustun qo'shish PostgreSQL 11+ da
faqat metama'lumot (jadval qayta yozilmaydi, qisqa ACCESS EXCLUSIVE qulf, `lock_timeout` bilan).
Trigger faqat `preview = true` qatorlarda ishlaydi — mavjud yozuvlar va talaba oqimi tekshirilmaydi.

Invariant DB darajasida: `preview = true` urinish faqat xodim rolidagi (instructor, admin,
super_admin) foydalanuvchida. CHECK boshqa jadvalga qaray olmaydi, shuning uchun trigger;
`FOR KEY SHARE` — FK tekshiruvi bilan bir xil qulf (deadlock'siz).

Orqaga qaytarish: trigger, funksiya va ustun o'chiriladi. Preview urinishlari bo'lsa teskari
migratsiya xato bilan to'xtaydi (aks holda ular oddiy talaba urinishiga aylanardi); ularni o'chirish —
ma'lumot o'chirish, egasining qarori.
"""

from django.db import migrations, models

FORWARD = """
CREATE FUNCTION courses_quiz_preview_staff_only() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM 1 FROM accounts_user
        WHERE id = NEW.student_id AND role IN ('instructor', 'admin', 'super_admin')
        FOR KEY SHARE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'courses_quizattempt.preview: user % is not staff', NEW.student_id
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER courses_quiz_preview_staff_only
BEFORE INSERT OR UPDATE OF preview, student_id ON courses_quizattempt
FOR EACH ROW WHEN (NEW.preview) EXECUTE FUNCTION courses_quiz_preview_staff_only();
"""

REVERSE = """
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM courses_quizattempt WHERE preview) THEN
        RAISE EXCEPTION 'courses 0015 reverse: preview rows exist, delete them first (owner decision)';
    END IF;
END;
$$;
DROP TRIGGER IF EXISTS courses_quiz_preview_staff_only ON courses_quizattempt;
DROP FUNCTION IF EXISTS courses_quiz_preview_staff_only();
"""


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
        ("courses", "0014_lecture_progress"),
    ]

    operations = [
        migrations.RunSQL("SET LOCAL lock_timeout = '5s'", migrations.RunSQL.noop),
        migrations.AddField(
            model_name="quizattempt",
            name="preview",
            field=models.BooleanField(
                db_default=False, default=False, verbose_name="ko'rib chiqish"
            ),
        ),
        migrations.RunSQL(FORWARD, REVERSE),
    ]
