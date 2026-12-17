"""GAM-01 (#576; ADR-0013): XP ledger DB darajasida faqat qo'shiladi (UPDATE va DELETE rad etiladi).

Naqsh `audit/0002` bilan bir xil. TRUNCATE ataylab bloklanmaydi (pytest-django transactional testlari).
Tuzatish — faqat yangi hodisa. Orqaga qaytarish: trigger va funksiya o'chiriladi.
"""

from django.db import migrations

FORWARD = """
CREATE FUNCTION gamification_xpevent_append_only() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'gamification_xpevent is append-only (% rejected)', TG_OP
        USING ERRCODE = 'restrict_violation';
END;
$$;

CREATE TRIGGER gamification_xpevent_append_only
BEFORE UPDATE OR DELETE ON gamification_xpevent
FOR EACH ROW EXECUTE FUNCTION gamification_xpevent_append_only();
"""

REVERSE = """
DROP TRIGGER IF EXISTS gamification_xpevent_append_only ON gamification_xpevent;
DROP FUNCTION IF EXISTS gamification_xpevent_append_only();
"""


class Migration(migrations.Migration):
    dependencies = [("gamification", "0001_initial")]

    operations = [migrations.RunSQL(FORWARD, REVERSE)]
