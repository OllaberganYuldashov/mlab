"""Talaba kodidagi "hook" naqshlari (AGR-05, INT-04; #211, egasining A qarori 2026-11-30).

Testlar talaba kodi ishlagan interpretatorda bajariladi (`docs/learn/sandbox.md`, qoldiq xavf).
Ataylab yozilgan kod oldindan hook qo'yib (`sys.settrace`, `json.dumps` ni almashtirish,
`signal.setitimer`, `os._exit`) test natijasini soxtalashtirishi mumkin. Bu modul shunday naqshlarni
**AST bilan** topadi: kod faqat `ast.parse` qilinadi, hech qachon bajarilmaydi (AGR-03).

Natija — faqat belgi (`Submission.code_flags`): ball o'zgarmaydi, o'qituvchi "shubhali holatlar"
panelida ko'radi va qarorni o'zi qabul qiladi. Bu himoya emas, aniqlash: `exec` bilan yashirilgan
kod `dynamic_code` belgisini oladi.
Kuchli himoya (testlar talaba kodisiz jarayonda) — R2/R3 backlog'i.

Tahlil iterativ (`ast.walk`, rekursiyasiz): juda chuqur ifoda tahlilni yiqitib, belgidan qochishga
imkon bermaydi. Parser rad etgan kod (sintaksis xatosi) sandbox'da ham ishlamaydi — belgi yo'q.
"""

from __future__ import annotations

import ast

TRACE = "trace"
AUDIT_HOOK = "audit_hook"
SIGNAL = "signal"
FRAME_ACCESS = "frame_access"
MONKEYPATCH = "monkeypatch"
PROCESS = "process"
DYNAMIC_CODE = "dynamic_code"

FLAGS: tuple[str, ...] = (
    TRACE,
    AUDIT_HOOK,
    SIGNAL,
    FRAME_ACCESS,
    MONKEYPATCH,
    PROCESS,
    DYNAMIC_CODE,
)

# To'liq nom (import taxalluslari yechilgandan keyin) → belgi.
_EXACT: dict[str, str] = {
    "sys.settrace": TRACE,
    "sys.setprofile": TRACE,
    "threading.settrace": TRACE,
    "threading.setprofile": TRACE,
    "threading.settrace_all_threads": TRACE,
    "threading.setprofile_all_threads": TRACE,
    "sys.addaudithook": AUDIT_HOOK,
    "sys._getframe": FRAME_ACCESS,
    "sys._current_frames": FRAME_ACCESS,
    "inspect.currentframe": FRAME_ACCESS,
    "inspect.stack": FRAME_ACCESS,
    "inspect.trace": FRAME_ACCESS,
    "inspect.getouterframes": FRAME_ACCESS,
    "inspect.getinnerframes": FRAME_ACCESS,
    "gc.get_objects": FRAME_ACCESS,
    "gc.get_referrers": FRAME_ACCESS,
    "gc.get_referents": FRAME_ACCESS,
    "sys.modules": MONKEYPATCH,
    "builtins.exec": DYNAMIC_CODE,
    "builtins.eval": DYNAMIC_CODE,
    "builtins.compile": DYNAMIC_CODE,
    "builtins.__import__": DYNAMIC_CODE,
    "importlib.import_module": DYNAMIC_CODE,
    "importlib.__import__": DYNAMIC_CODE,
}

# Prefiks (modul yoki uning qismi) → belgi.
_PREFIX: dict[str, str] = {
    "sys.monitoring": TRACE,
    "ctypes": PROCESS,
    "subprocess": PROCESS,
    "pty": PROCESS,
    "_posixsubprocess": PROCESS,
}

_SIGNAL_FUNCS = frozenset(
    {"signal", "setitimer", "alarm", "pthread_kill", "raise_signal", "set_wakeup_fd"}
)
_OS_PROCESS = frozenset(
    {
        "_exit",
        "fork",
        "forkpty",
        "kill",
        "killpg",
        "write",
        "dup",
        "dup2",
        "fdopen",
        "openpty",
        "system",
        "popen",
        "posix_spawn",
        "posix_spawnp",
    }
)
_OS_PROCESS_PREFIX = ("exec", "spawn")

# Frame va funksiya ichki atributlari: yashirin test manbasi va natija shu yo'l bilan o'qiladi.
_FRAME_ATTRS = frozenset(
    {
        "f_back",
        "f_globals",
        "f_locals",
        "f_builtins",
        "f_trace",
        "tb_frame",
        "gi_frame",
        "cr_frame",
        "ag_frame",
        "__globals__",
        "__code__",
        "__closure__",
        "__subclasses__",
    }
)

# Bu modullarga (va ularning atributlariga) yozish — test infratuzilmasini almashtirish.
_PROTECTED_ROOTS = frozenset(
    {
        "builtins",
        "json",
        "sys",
        "os",
        "io",
        "math",
        "time",
        "signal",
        "threading",
        "gc",
        "inspect",
        "types",
        "importlib",
        "traceback",
        "pickle",
        "unittest",
        "pytest",
    }
)
_PROTECTED_PREFIX = ("numpy.testing",)
_WRITABLE = frozenset({"os.environ"})  # muhit o'zgaruvchisi — hook emas

_BARE_DYNAMIC = frozenset({"exec", "eval", "compile", "__import__"})
_PATH_MARKERS = ("/proc/", "/dev/fd")


def _aliases(tree: ast.AST) -> dict[str, str]:
    """Import qilingan nomlar → to'liq nom (`import sys as s` → `s: sys`), funksiya ichida ham."""
    names = {"__builtins__": "builtins"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    names[alias.asname] = alias.name
                else:
                    root = alias.name.split(".", 1)[0]
                    names[root] = root
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for alias in node.names:
                names[alias.asname or alias.name] = f"{node.module}.{alias.name}"
    return names


def _qualname(node: ast.AST, aliases: dict[str, str]) -> str | None:
    """`s.settrace` → `sys.settrace`; `getattr(sys, "settrace")` ham. Modul bo'lmasa — None."""
    parts: list[str] = []
    while True:
        if isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "getattr"
            and len(node.args) >= 2
            and isinstance(node.args[1], ast.Constant)
            and isinstance(node.args[1].value, str)
        ):
            parts.append(node.args[1].value)
            node = node.args[0]
        elif isinstance(node, ast.Name):
            base = aliases.get(node.id)
            if base is None:
                return None
            return ".".join([base, *reversed(parts)])
        else:
            return None


def _name_flag(name: str) -> str | None:
    if name in _EXACT:
        return _EXACT[name]
    for prefix, flag in _PREFIX.items():
        if name == prefix or name.startswith(prefix + "."):
            return flag
    module, _, func = name.rpartition(".")
    if module == "signal" and func in _SIGNAL_FUNCS:
        return SIGNAL
    if module == "os" and (func in _OS_PROCESS or func.startswith(_OS_PROCESS_PREFIX)):
        return PROCESS
    return None


def _protected(name: str | None) -> bool:
    if name is None or name in _WRITABLE:
        return False
    return name.split(".", 1)[0] in _PROTECTED_ROOTS or name.startswith(_PROTECTED_PREFIX)


def _write_targets(node: ast.AST) -> list[ast.expr]:
    if isinstance(node, ast.Assign):
        return list(node.targets)
    if isinstance(node, (ast.AugAssign, ast.AnnAssign)):
        return [node.target]
    if isinstance(node, ast.Delete):
        return list(node.targets)
    return []


def code_flags(code: str) -> list[str]:
    """Topilgan belgilar (tartiblangan, takrorsiz). Kod bajarilmaydi; tahlil qilinmasa — `[]`."""
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return []
    aliases = _aliases(tree)
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if flag := _name_flag(alias.name):
                    found.add(flag)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for alias in node.names:
                if flag := _name_flag(f"{node.module}.{alias.name}"):
                    found.add(flag)
        elif isinstance(node, (ast.Attribute, ast.Name)) or (
            isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        ):
            if isinstance(node, ast.Attribute) and node.attr in _FRAME_ATTRS:
                found.add(FRAME_ACCESS)
            if isinstance(node, ast.Name) and node.id in _BARE_DYNAMIC and node.id not in aliases:
                found.add(DYNAMIC_CODE)
            if isinstance(node, ast.Name) and node.id == "__builtins__":
                found.add(MONKEYPATCH)
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in {"setattr", "delattr"}
                and node.args
                and _protected(_qualname(node.args[0], aliases))
            ):
                found.add(MONKEYPATCH)
            name = _qualname(node, aliases)
            if name and (flag := _name_flag(name)):
                found.add(flag)
        elif (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and any(marker in node.value for marker in _PATH_MARKERS)
        ):
            found.add(PROCESS)
        for target in _write_targets(node):
            if isinstance(target, (ast.Attribute, ast.Subscript)) and _protected(
                _qualname(target.value, aliases)
            ):
                found.add(MONKEYPATCH)
    return sorted(found)
