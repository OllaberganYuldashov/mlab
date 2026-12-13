"""ARX-08 (#556): ilovalar chegarasi — view boshqa ilovaning `views` modulini import qilmaydi.

View → view bog'liqligi qatlamni buzadi: umumiy yordamchi (kirish konteksti, ko'rinadigan guruhlar,
throttle) servis modulida bo'ladi (`apps/<app>/access.py`, `throttles.py` ...). Qoida AST bilan:
`apps/*/views*.py` va `apps/*/*_views.py` ichida `apps.<boshqa>.views` yoki
`from apps.<boshqa> import views` importi bo'lmasligi kerak.
"""

from __future__ import annotations

import ast
from pathlib import Path

APPS = Path(__file__).resolve().parents[1] / "apps"


def _view_modules() -> list[Path]:
    files = set(APPS.glob("*/views*.py")) | set(APPS.glob("*/*_views.py"))
    return sorted(files)


def _cross_app_view_imports(path: Path) -> list[str]:
    own_app = path.parent.name
    found: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            parts = node.module.split(".")
            if parts[0] != "apps" or len(parts) < 2 or parts[1] == own_app:
                continue
            if len(parts) == 3 and parts[2] == "views":
                found.append(f"{node.module} ({node.lineno}-qator)")
            if len(parts) == 2 and any(alias.name == "views" for alias in node.names):
                found.append(f"{node.module}.views ({node.lineno}-qator)")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                if parts[0] == "apps" and parts[1:2] != [own_app] and parts[2:] == ["views"]:
                    found.append(f"{alias.name} ({node.lineno}-qator)")
    return found


def test_arx_08_view_modules_found() -> None:
    names = {p.relative_to(APPS).as_posix() for p in _view_modules()}
    assert "labs/views.py" in names
    assert "grading/views_student.py" in names
    assert "sections/member_views.py" in names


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
    """Qoidaning o'zi ishlaydi: soxta modulda uchala shakl ham topiladi, o'z ilovasi — yo'q."""
    app = tmp_path / "chat"
    app.mkdir()
    module = app / "views.py"
    module.write_text(
        "from apps.labs.views import x\n"
        "from apps.labs import views\n"
        "import apps.grading.views\n"
        "from apps.chat.views import own\n"
        "from apps.sections.access import ok\n",
        encoding="utf-8",
    )
    assert len(_cross_app_view_imports(module)) == 3
