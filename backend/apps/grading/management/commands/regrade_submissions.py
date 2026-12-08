"""#489 (AGR-02, ADM-02): infratuzilma xatosidan keyin topshiriqlarni qayta baholash.

    manage.py regrade_submissions --since 2026-12-08T09:00:00+05:00 \
        [--error sandbox_unavailable] [--dry-run]

Faqat `error/<xato kodi>` va `finished_at >= --since` yozuvlar `queued` ga qaytadi (`attempts=0`),
har biriga audit yozuvi. Runbook — `docs/learn/sandbox.md` "Baholash nosozligi".
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from apps.grading import service


def _aware(raw: str) -> datetime:
    try:
        value = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise CommandError(f"--since ISO 8601 bo'lishi kerak: {raw!r}") from exc
    if value.tzinfo is None:
        raise CommandError("--since vaqt zonasi bilan bo'lsin (masalan, +05:00)")
    return value


class Command(BaseCommand):
    help = "error/<xato> holatidagi topshiriqlarni qayta navbatga qo'yadi (#489)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--error", default="sandbox_unavailable", help="Submission.error kodi")
        parser.add_argument(
            "--since", required=True, help="finished_at >= (ISO, vaqt zonasi bilan)"
        )
        parser.add_argument("--dry-run", action="store_true", help="Faqat ro'yxat, o'zgartirmaydi")

    def handle(self, *args: Any, **options: Any) -> None:
        error = str(options["error"]).strip()
        if not error:
            raise CommandError("--error bo'sh bo'lmasin")
        since = _aware(str(options["since"]))
        result = service.regrade_errors(error, since, dry_run=bool(options["dry_run"]))
        if options["dry_run"]:
            ids = ", ".join(map(str, result.requeued)) or "-"
            self.stdout.write(f"Dry-run: {len(result.requeued)} ta topshiriq ({ids})")
            return
        self.stdout.write(
            f"Qayta navbatga qo'yildi: {len(result.requeued)}; "
            f"o'tkazib yuborildi: {len(result.skipped)} (ochiq urinish bor)"
        )
