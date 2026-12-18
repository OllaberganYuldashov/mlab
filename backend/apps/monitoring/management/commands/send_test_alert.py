"""NFR-17 (#551): SMTP sozlamasini sinash — `ALERT_EMAIL_TO` ga sinov email.

Serverda: `docker compose -f deploy/compose.prod.yaml --env-file /opt/mlab/.env run --rm migrate \
python manage.py send_test_alert` (docs/learn/alerting.md).
Xato bo'lsa faqat xato turi chiqadi (parol va server javobi matni emas).
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone


class Command(BaseCommand):
    help = "ALERT_EMAIL_TO manzillariga sinov ogohlantirishini yuboradi (SMTP tekshiruvi)."

    def handle(self, *args: Any, **options: Any) -> None:
        recipients = list(settings.ALERT_EMAIL_TO)
        if not recipients:
            raise CommandError(
                "ALERT_EMAIL_TO bo'sh — kimga yuborishni bilmayman (docs/learn/alerting.md)."
            )
        local = timezone.localtime().strftime("%Y-%m-%d %H:%M")
        body = (
            f"Bu MLab serveridan sinov xabari ({local}, Toshkent vaqti).\n"
            "Uni olgan bo'lsangiz — 5xx, navbat, sandbox va disk ogohlantirishlari "
            "shu manzilga keladi."
        )
        try:
            send_mail("[MLab] Sinov ogohlantirishi", body, None, recipients, fail_silently=False)
        except Exception as exc:
            raise CommandError(
                f"Email yuborilmadi: {type(exc).__name__}. EMAIL_HOST, EMAIL_PORT, "
                "EMAIL_USE_TLS va ilova parolini tekshiring (docs/learn/alerting.md)."
            ) from None
        self.stdout.write(self.style.SUCCESS(f"Yuborildi: {len(recipients)} ta manzil."))
