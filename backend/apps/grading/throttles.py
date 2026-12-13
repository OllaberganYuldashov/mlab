"""Jurnal va hisobot eksporti tezlik cheklovi (RPT-01, #635).

`grading.views_gradebook` va `reports.views` umumiy ishlatadi — view modulida emas (ARX-08).
"""

from __future__ import annotations

from config.api import UserSettingThrottle


class GradebookExportThrottle(UserSettingThrottle):
    """Excel eksport (jurnal va hisobotlar, RPT-01) — o'qituvchi bo'yicha umumiy cheklov."""

    scope = "gradebook-export"
    setting_name = "GRADEBOOK_EXPORT_RATE"
