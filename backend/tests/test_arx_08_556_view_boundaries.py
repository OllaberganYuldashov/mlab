"""ARX-08 (#556, #635): ilovalar chegarasi — view boshqa ilovaning view modulini import qilmaydi.

View → view bog'liqligi qatlamni buzadi: umumiy yordamchi (kirish konteksti, ko'rinadigan guruhlar,
throttle) servis modulida bo'ladi (`apps/<app>/access.py`, `throttles.py` ...). Qoida AST bilan:
`apps/*/views*.py`, `apps/*/*_views.py` (va view saqlovchi `labs/integrity.py`,
`labs/progress.py`) ichida boshqa ilovaning `views`, `views_*` yoki `*_views` moduli importi
bo'lmasligi kerak (#635: avval faqat `views`; `sections.member_views` dagi `_visible_section_id`
va `STAFF_OR_INSTRUCTOR` 13 ta modulda import qilinardi).
"""

from __future__ import annotations

import ast
from pathlib import Path

APPS = Path(__file__).resolve().parents[1] / "apps"


# View klasslari bor, lekin nomi `views` bilan emas (#635).
EXTRA_VIEW_MODULES = ("labs/integrity.py", "labs/progress.py")


def _is_view_module_name(name: str) -> bool:
    return name == "views" or name.startswith("views_") or name.endswith("_views")


def _view_modules() -> list[Path]:
    files = set(APPS.glob("*/views*.py")) | set(APPS.glob("*/*_views.py"))
    files |= {APPS / rel for rel in EXTRA_VIEW_MODULES}
    return sorted(files)


def _cross_app_view_imports(path: Path) -> list[str]:
    own_app = path.parent.name
    found: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            parts = node.module.split(".")
            if parts[0] != "apps" or len(parts) < 2 or parts[1] == own_app:
                continue
            if len(parts) == 3 and _is_view_module_name(parts[2]):
                found.append(f"{node.module} ({node.lineno}-qator)")
            if len(parts) == 2:
                found += [
                    f"{node.module}.{alias.name} ({node.lineno}-qator)"
                    for alias in node.names
                    if _is_view_module_name(alias.name)
                ]
        elif isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                if (
                    parts[0] == "apps"
                    and parts[1:2] != [own_app]
                    and len(parts) == 3
                    and _is_view_module_name(parts[2])
                ):
                    found.append(f"{alias.name} ({node.lineno}-qator)")
    return found


def test_arx_08_view_modules_found() -> None:
    names = {p.relative_to(APPS).as_posix() for p in _view_modules()}
    assert "labs/views.py" in names
    assert "grading/views_student.py" in names
    assert "sections/member_views.py" in names
    assert "labs/integrity.py" in names


def test_arx_08_views_do_not_import_other_apps_views() -> None:
    violations = {
        p.relative_to(APPS).as_posix(): bad
        for p in _view_modules()
        if (bad := _cross_app_view_imports(p))
    }
    assert violations == {}, (
        "View boshqa ilovaning views modulini import qilmasin — yordamchini servisga ko'chiring "
        f"(masalan, apps/sections/access.py): {violations}"
    )


def test_arx_08_checker_detects_violation(tmp_path: Path) -> None:
    """Qoida ishlaydi: soxta modulda barcha shakllar topiladi, o'z ilovasi va servis — yo'q."""
    app = tmp_path / "chat"
    app.mkdir()
    module = app / "views.py"
    module.write_text(
        "from apps.labs.views import x\n"
        "from apps.labs import views\n"
        "import apps.grading.views\n"
        "from apps.sections.member_views import STAFF\n"
        "from apps.grading.views_score import y\n"
        "from apps.sections import window_views\n"
        "import apps.monitoring.views_activity\n"
        "from apps.chat.views import own\n"
        "from apps.chat.member_views import own2\n"
        "from apps.sections.access import ok\n"
        "from apps.sections import access\n"
        "from apps.labs.reviews import not_a_view\n",
        encoding="utf-8",
    )
    assert len(_cross_app_view_imports(module)) == 7
