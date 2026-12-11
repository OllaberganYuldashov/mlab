"""`manage.py check_lab_solutions ../content` + `--python <venv python>`, `--docker <image>`
yoki `--launcher <url>` (token — `SANDBOX_LAUNCHER_TOKEN` muhit o'zgaruvchisidan, #490).

Har topshiriq va har variant uchun yechim barcha (ko'rinadigan va yashirin) testlardan o'tishini
tekshiradi (I3-15; AGR-07). Xato bo'lsa — ro'yxat va chiqish kodi 1.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from apps.grading.service import GRADING_BUDGET
from apps.grading.solutions import check_labs, docker_runner, launcher_runner, local_runner


class Command(BaseCommand):
    help = "Kontent yechimlarini sandbox runner orqali barcha variantlarda tekshiradi."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("root", type=Path)
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument("--python", help="sandbox/requirements.txt o'rnatilgan Python")
        group.add_argument("--docker", help="sandbox image nomi (masalan, mlab-sandbox:dev)")
        group.add_argument("--launcher", help="ishlayotgan sandbox-launcher URL'i (to'liq zanjir)")
        parser.add_argument("--lab", help="faqat shu topshiriq (masalan, A01)")

    def handle(self, *args: Any, **options: Any) -> None:
        root: Path = options["root"]
        if options["python"]:
            run = local_runner(options["python"], root.resolve() / "datasets")
        elif options["launcher"]:
            token = str(settings.SANDBOX_LAUNCHER_TOKEN)
            if not token:  # har variant 401 bilan "runner_failed" bo'lmasin — darhol to'xtaymiz
                raise CommandError("--launcher uchun SANDBOX_LAUNCHER_TOKEN kerak (#490)")
            run = launcher_runner(options["launcher"], token)
        else:
            run = docker_runner(options["docker"])
        slowest = 0.0
        runner = run

        def timed(payload: dict[str, Any]) -> dict[str, Any]:
            # #547: eng sekin urinish — `GRADING_BUDGET` ga qancha zaxira qolganini ko'rsatadi.
            nonlocal slowest
            started = time.monotonic()
            try:
                return runner(payload)
            finally:
                slowest = max(slowest, time.monotonic() - started)

        checked, failures = check_labs(root, timed, options.get("lab"))
        self.stdout.write(f"Eng sekin urinish: {slowest:.1f} s (byudjet {GRADING_BUDGET} s)")
        for failure in failures:
            self.stderr.write(str(failure))
        if failures:
            raise CommandError(f"{len(failures)} ta xato ({checked} ta variant tekshirildi)")
        self.stdout.write(f"OK: {checked} ta variant, barcha testlar o'tdi")
