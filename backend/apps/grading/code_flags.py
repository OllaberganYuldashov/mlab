"""Talaba kodidagi "hook" naqshlari (AGR-05, INT-04; #211, egasining A qarori 2026-11-30).

Testlar talaba kodi ishlagan interpretatorda bajariladi (`docs/learn/sandbox.md`, qoldiq xavf).
Ataylab yozilgan kod oldindan hook qo'yib (`sys.settrace`, `json.dumps` ni almashtirish,
`signal.setitimer`, `os._exit`) test natijasini soxtalashtirishi mumkin; import'siz yo'llar
(`__self__`, `__dict__`, nishoni yechilmaydigan yozish) ham hisobga olinadi (#545).
Bu modul shunday naqshlarni
**AST bilan** topadi: kod faqat `ast.parse` qilinadi, hech qachon bajarilmaydi (AGR-03).

Natija — faqat belgi (`Submission.code_flags`): ball o'zgarmaydi, o'qituvchi "shubhali holatlar"
panelida ko'radi va qarorni o'zi qabul qiladi. Bu himoya emas, aniqlash: `exec` bilan yashirilgan
kod `dynamic_code` belgisini oladi.
Kuchli himoya (testlar talaba kodisiz jarayonda) — R2/R3 backlog'i.

Import taxalluslari Python sohasi bo'yicha yechiladi (#412): funksiya ichidagi
`import math as exec` butun faylga tarqalmaydi. Tahlil iterativ (oshkor stek, rekursiyasiz):
juda chuqur ifoda tahlilni yiqitib, belgidan qochishga imkon bermaydi. Parser rad etgan kod
(sintaksis xatosi) sandbox'da ham ishlamaydi — belgi yo'q.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator

TRACE = "trace"
AUDIT_HOOK = "audit_hook"
SIGNAL = "signal"
FRAME_ACCESS = "frame_access"
MONKEYPATCH = "monkeypatch"
PROCESS = "process"
DYNAMIC_CODE = "dynamic_code"
# #547: AST belgisi emas — worker qo'yadi (ketma-ket vaqt tugashi, `service.TIMEOUT_STREAK`).
REPEATED_TIMEOUT = "repeated_timeout"

FLAGS: tuple[str, ...] = (
    TRACE,
    AUDIT_HOOK,
    SIGNAL,
    FRAME_ACCESS,
    MONKEYPATCH,
    PROCESS,
    DYNAMIC_CODE,
    REPEATED_TIMEOUT,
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
    # Runner `python -I runner.py` — `__main__`: uning funksiyalarini almashtirish testlarni
    # soxtalashtiradi (#167, I3 security-review). Talaba kodiga `__main__` moduli kerak emas.
    "__main__": MONKEYPATCH,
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
        "f_code",
        "tb_frame",
        "tb_next",
        "gi_frame",
        "cr_frame",
        "ag_frame",
        "__globals__",
        "__code__",
        "__closure__",
        "__func__",
        "__subclasses__",
    }
)

# #545 (S-02): import'siz yo'l bilan modul yoki obyekt lug'atiga yetish (o'qish ham) — MONKEYPATCH.
_PATCH_ATTRS = frozenset(
    {"__self__", "__dict__", "__builtins__", "__setattr__", "__delattr__", "__getattribute__"}
)
# `self.__dict__.update(kw)` — o'z obyekti, odatiy OOP idiomasi.
_OWN = frozenset({"self", "cls"})

# Import qilingan modul (va uning atributlari) ga yozish — test infratuzilmasini almashtirish
# (#545: ruxsat ro'yxati teskari — har qanday modul himoyalangan, faqat odatiy sozlamalar ruxsat).
_WRITABLE = frozenset({"os.environ"})
_WRITABLE_PREFIX = (
    "pandas.options",
    "matplotlib.rcParams",
    "matplotlib.pyplot.rcParams",
)

# Runner va testlar tayanadigan modullar: ularni oddiy nomga bog'lash (`b = builtins`) ham belgi.
_MODULE_NAMES = frozenset(
    {
        "builtins",
        "json",
        "sys",
        "os",
        "io",
        "time",
        "signal",
        "contextlib",
        "threading",
        "gc",
        "inspect",
        "types",
        "importlib",
        "traceback",
        "__main__",
    }
)

_BARE_DYNAMIC = frozenset({"exec", "eval", "compile", "__import__"})
_PATH_MARKERS = ("/proc/", "/dev/fd")


Aliases = dict[str, frozenset[str]]
_SCOPES = (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)


def _inner(scope: ast.AST) -> list[ast.AST]:
    """Soha ichida bajariladigan qism (tana)."""
    if isinstance(scope, ast.Lambda):
        return [scope.body]
    return list(getattr(scope, "body", []))


def _outer(scope: ast.AST) -> list[ast.AST]:
    """Tashqi sohada hisoblanadigan qism: dekorator, argument default/annotatsiya, bazalar."""
    if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef)):
        parts: list[ast.AST] = [*scope.decorator_list, scope.args]
        return [*parts, scope.returns] if scope.returns else parts
    if isinstance(scope, ast.ClassDef):
        return [*scope.decorator_list, *scope.bases, *scope.keywords]
    if isinstance(scope, ast.Lambda):
        return [scope.args]
    return []


def _own_imports(scope: ast.AST) -> Aliases:
    """Shu sohaning o'zidagi importlar (ichki funksiya/sinfnikisiz): nom → to'liq nomlar.

    Bir nom bir sohada bir necha marta import qilinsa — hammasi saqlanadi (`import sys`,
    keyin `import math as sys`): qaysi biri ishlashini statik bilib bo'lmaydi, hammasi tekshiriladi.
    """
    found: dict[str, set[str]] = {}
    stack = _inner(scope)
    while stack:
        node = stack.pop()
        if isinstance(node, _SCOPES):
            continue  # ichki soha — o'z importlari o'ziga
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    found.setdefault(alias.asname, set()).add(alias.name)
                else:
                    root = alias.name.split(".", 1)[0]
                    found.setdefault(root, set()).add(root)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for alias in node.names:
                name = alias.asname or alias.name
                found.setdefault(name, set()).add(f"{node.module}.{alias.name}")
        stack.extend(ast.iter_child_nodes(node))
    return {name: frozenset(targets) for name, targets in found.items()}


def _scoped(tree: ast.AST) -> Iterator[tuple[ast.AST, Aliases]]:
    """Har tugun va unda ko'rinadigan import taxalluslari (#412: Python sohasi qoidasi).

    Funksiya ichidagi `import math as exec` faylning qolganiga tarqalmaydi; sinf tanasidagi
    import metodlarga ko'rinmaydi; dekorator va default'lar tashqi sohada. Iterativ — rekursiyasiz.
    """
    base: Aliases = {"__builtins__": frozenset({"builtins"})}
    # (tugun, shu yerdagi taxalluslar, ichki soha meros oladigan taxalluslar)
    stack: list[tuple[ast.AST, Aliases, Aliases]] = [(tree, base, base)]
    while stack:
        node, aliases, enclosing = stack.pop()
        yield node, aliases
        if isinstance(node, _SCOPES):
            inner = {**enclosing, **_own_imports(node)}
            nested = enclosing if isinstance(node, ast.ClassDef) else inner
            stack.extend((child, aliases, enclosing) for child in _outer(node))
            stack.extend((child, inner, nested) for child in _inner(node))
        else:
            stack.extend((child, aliases, enclosing) for child in ast.iter_child_nodes(node))


def _qualnames(node: ast.AST, aliases: Aliases) -> list[str]:
    """`s.settrace` → `sys.settrace`; `getattr(sys, "settrace")` ham. Modul bo'lmasa — []."""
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
            tail = list(reversed(parts))
            return [".".join([base, *tail]) for base in sorted(aliases.get(node.id, ()))]
        else:
            return []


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


def _under(name: str, prefixes: tuple[str, ...]) -> bool:
    return any(name == p or name.startswith(p + ".") for p in prefixes)


def _protected(name: str) -> bool:
    """`name` import'dan yechilgan (modul ildizli): ruxsat ro'yxatidan tashqari — himoyalangan."""
    return name not in _WRITABLE and not _under(name, _WRITABLE_PREFIX)


def _unresolved(node: ast.AST) -> bool:
    """Yozish nishoni oddiy zanjir emas (`a.b[0].c` emas): `f().x`, `type(x).y`, `(lambda: 0).z`.

    Bunday nishonning kimligini statik bilib bo'lmaydi — u modul yoki builtins bo'lishi mumkin.
    """
    while isinstance(node, (ast.Attribute, ast.Subscript)):
        node = node.value
    if (  # `type(self).count += 1` — o'z sinfi
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "type"
        and len(node.args) == 1
        and isinstance(node.args[0], ast.Name)
        and node.args[0].id in _OWN
    ):
        return False
    return not isinstance(node, ast.Name)


def _write_targets(node: ast.AST) -> list[ast.expr]:
    """Yozish nishonlari: tayinlash, `del`, `for`, comprehension, `with ... as`; tuple ochiladi."""
    if isinstance(node, ast.Assign):
        raw = list(node.targets)
    elif isinstance(node, (ast.AugAssign, ast.AnnAssign, ast.For, ast.AsyncFor, ast.comprehension)):
        raw = [node.target]
    elif isinstance(node, ast.Delete):
        raw = list(node.targets)
    elif isinstance(node, ast.withitem) and node.optional_vars is not None:
        raw = [node.optional_vars]
    else:
        return []
    out: list[ast.expr] = []
    while raw:
        target = raw.pop()
        if isinstance(target, (ast.Tuple, ast.List)):
            raw.extend(target.elts)
        elif isinstance(target, ast.Starred):
            raw.append(target.value)
        else:
            out.append(target)
    return out


def code_flags(code: str) -> list[str]:
    """Topilgan belgilar (tartiblangan, takrorsiz). Kod bajarilmaydi; tahlil qilinmasa — `[]`."""
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return []
    found: set[str] = set()
    for node, aliases in _scoped(tree):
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
                isinstance(node, ast.Attribute)
                and node.attr in _PATCH_ATTRS
                and not (isinstance(node.value, ast.Name) and node.value.id in _OWN)
            ):
                found.add(MONKEYPATCH)
            if (  # `vars(x)` — `x.__dict__` ning o'zi
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "vars"
                and node.args
                and "vars" not in aliases
            ):
                found.add(MONKEYPATCH)
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in {"getattr", "setattr", "delattr", "hasattr"}
                and len(node.args) >= 2
                and isinstance(node.args[1], ast.Constant)
                and node.args[1].value in _FRAME_ATTRS | _PATCH_ATTRS
            ):
                attr = node.args[1].value
                found.add(MONKEYPATCH if attr in _PATCH_ATTRS else FRAME_ACCESS)
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in {"setattr", "delattr"}
                and node.args
                and (
                    _unresolved(node.args[0])
                    or any(_protected(n) for n in _qualnames(node.args[0], aliases))
                )
            ):
                found.add(MONKEYPATCH)
            for name in _qualnames(node, aliases):
                if flag := _name_flag(name):
                    found.add(flag)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if any(marker in node.value for marker in _PATH_MARKERS):
                found.add(PROCESS)
            if node.value == "__builtins__":  # `globals()["__builtins__"]`
                found.add(MONKEYPATCH)
        if (  # `b = builtins` — modulning o'zini oddiy nomga bog'lash (keyin `b.x = ...`)
            isinstance(node, ast.Assign)
            and isinstance(node.value, (ast.Name, ast.Attribute))
            and any(
                name == base for name in _qualnames(node.value, aliases) for base in _MODULE_NAMES
            )
        ):
            found.add(MONKEYPATCH)
        for target in _write_targets(node):
            if isinstance(target, (ast.Attribute, ast.Subscript)) and (
                _unresolved(target.value)
                or any(_protected(n) for n in _qualnames(target.value, aliases))
            ):
                found.add(MONKEYPATCH)
    return sorted(found)
