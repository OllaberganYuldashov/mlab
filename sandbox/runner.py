"""Sandbox runner (ADR-0007 4-band; AGR-03, AGR-05; I3-05, #204).

Konteyner ichida ishlaydi: stdin'dan bitta JSON, stdout'ga bitta JSON. Faqat standart kutubxona.

Kirish:
  {"code": "<talaba kodi>", "params": {...}, "time_limit": 10, "budget": 25,
   "tests": [{"step": "load", "kind": "visible" | "hidden",
              "source": "def test_x(ns, params): ..."}]}
Chiqish:
  {"status": "ok" | "code_error" | "bad_input",
   "error": "<talaba kodi xatosi: tur va qisqa xabar>" | null,
   "stdout": "<talaba chiqishi, qisqartirilgan>",
   "timed_out": true | false,
   "timings": {"started", "import_ms", "ready_wait_ms", "code_ms", "tests_ms"},
   "tests": [{"step", "kind", "name", "passed", "message", "ms"}]}
Chiqish kodi: 0 — natija, 2 — `bad_input`, 3 — bola tayyor bo'lmadi (talaba kodi hali boshlanmagan,
infratuzilma xatosi: launcher 503 qaytaradi, worker qayta urinadi).

Iliq konteyner (#727): bola jarayon stdin o'qilishidan OLDIN yaratiladi, `PRELOAD` kutubxonalarini
import qiladi va kodni kutadi. Launcher konteynerni oldindan ko'tarsa, start va import vaqti talaba
kutadigan vaqtga kirmaydi. So'rov kelishi bilan ota `go` yuboradi va bola qolgan importlarni
tashlaydi: sovuq konteyner talabaga kerak bo'lmagan kutubxonani kutib o'tirmaydi. Bitta konteyner —
baribir bitta urinish. `timings` ni launcher logga yozadi va javobdan olib tashlaydi.

Vaqt (#547, S-06): `time_limit` — talaba kodi va har test uchun; `budget` — butun topshiriq uchun
(kod + barcha test fayllari). Byudjet tugasa ota bolani o'ldiradi: `code_error` "Vaqt tugadi
(umumiy N s)", tugagan fayllar natijasi saqlanadi, qolganlari o'tmagan. `timed_out` — vaqt tugadimi
(ota o'lchaydi): worker shu bo'yicha ketma-ket vaqt tugashiga cooldown beradi.

Ikki jarayon (#204):
- **Ota** (shu fayl, `main`) kirishni, testlarni va natija kanalini (asl stdout) ushlaydi.
  Talaba kodini bajarmaydi, test manbasini kompilyatsiya qilmaydi (test nomlari — `ast` bilan).
- **Bola** (`--child`, yangi interpretator — ota xotirasi meros qolmaydi) talaba kodini bajaradi.
  Oldin faqat kod va parametrlarni oladi; testlar kod tugagandan keyin bittadan beriladi: avval
  ko'rinadiganlar, keyin yashirinlar. Bolaning stdout/stderr'i — alohida pipe: ota uni faqat
  1-bosqichda (talaba kodi) o'qiydi va yopadi, testlar paytida talaba hech narsa chiqara olmaydi.
- Natija — faqat ota yozgan JSON. Bola javobi qat'iy tekshiriladi: har test fayliga yangi nonce,
  qatorlar soni = `ast` dagi test funksiyalari soni. Yashirin test nomi va xabarini ota qo'yadi
  (AGR-05): bola faqat `passed` va `ms` ni bera oladi. Kod fonda thread yoki jarayon qoldirsa —
  `code_error`.

Testlar talaba kodidan oldin olingan toza `builtins` nusxasi bilan yuklanadi va bajariladi (#545).
Qoldiq xavf (`docs/learn/sandbox.md`, #496): testlar talaba obyektlarini chaqiradi
(`ns["model"].predict`), shuning uchun ataylab yozilgan obyekt (masalan, `__eq__` doim `True`)
testni aldashi mumkin. Kod saqlanadi va o'qituvchi ko'radi.
"""

from __future__ import annotations

import ast
import builtins
import contextlib
import importlib
import io
import json
import os
import secrets
import select
import signal
import subprocess
import sys
import time
import traceback
from types import FrameType
from typing import Any

MAX_INPUT = 2_000_000  # bayt: kod + testlar
MAX_STDOUT = 64_000  # belgi: talaba chiqishi
MAX_MESSAGE = 500  # belgi: ko'rinadigan test xabari
MAX_RESULT = 256_000  # bayt: butun natija (ADR-0007)
MAX_REPLY = 64_000  # bayt: bolaning bitta javob qatori
DEFAULT_TIME_LIMIT = (
    10  # s: talaba kodi va har test uchun alohida; umumiy chegara — launcher (60 s)
)
DEFAULT_BUDGET = 25  # s: butun topshiriq — launcher slotini 60 s band qilmaslik uchun (#547)
MAX_BUDGET = 55  # s: launcher konteyner umri (60 s) dan kichik
READY_LIMIT = 20  # s: `go` dan keyin bola tayyor bo'lishi (odatda < 0,5 s); + budget < 60 s
GRACE = 5  # s: bola `_Timeout` ni yutib yuborsa, ota shu qo'shimcha vaqtdan keyin o'ldiradi

# #727: lab yechimlari ko'p ishlatadigan kutubxonalar, eng ko'p kerak bo'ladigani oldin. Talaba
# baribir o'zi `import` yozadi (nomlar fazosi bo'sh), faqat modul `sys.modules` da tayyor turadi.
# Ichki modullar alohida qatorda: `go` kelganda bola ko'pi bilan bitta qadamni (~0,3 s) tugatadi.
PRELOAD = (
    "numpy",
    "pandas._libs",
    "pandas",
    "scipy.sparse",
    "scipy.optimize",
    "scipy.stats",
    "sklearn.base",
    "sklearn.linear_model",
    "sklearn.model_selection",
    "sklearn.pipeline",
    "sklearn.neighbors",
    "sklearn.datasets",
    "sklearn.tree",
    "sklearn.cluster",
    "sklearn.ensemble",
    "sklearn.neural_network",
    "matplotlib",
    "matplotlib.figure",
    "matplotlib.pyplot",
    "scipy.signal",
)

CODE_FAILED = "RuntimeError: kod xato bilan tugagan"
TEST_FILE_ERROR = "Test faylida xato (o'qituvchiga xabar bering)"
CHANNEL_ERROR = "Kod natija kanaliga aralashdi yoki jarayon kutilmaganda tugadi"
BACKGROUND_ERROR = "Kod fonda ishlayotgan thread yoki jarayon qoldirdi — bunga ruxsat yo'q"


class _Timeout(BaseException):
    """BaseException: talabaning `except Exception` bloki uni yutib yubora olmaydi."""


class _Broken(Exception):
    """Bola javobi kelmadi yoki noto'g'ri (`os._exit`, soxta qator, vaqt)."""


def _alarm(_signum: int, _frame: FrameType | None) -> None:
    raise _Timeout


def _short(exc: BaseException) -> str:
    text = f"{type(exc).__name__}: {exc}".strip()
    return text[:MAX_MESSAGE]


def _student_error(exc: BaseException, filename: str) -> str:
    """Faqat talaba kodi qatorlari: runner ichki traceback'i ko'rsatilmaydi."""
    frames = [f for f in traceback.extract_tb(exc.__traceback__) if f.filename == filename]
    where = f" ({frames[-1].lineno}-qator)" if frames else ""
    return f"{_short(exc)}{where}"[:MAX_MESSAGE]


def _limited(seconds: int) -> contextlib.AbstractContextManager[None]:
    @contextlib.contextmanager
    def manager() -> Any:
        signal.signal(signal.SIGALRM, _alarm)
        signal.alarm(seconds)
        try:
            yield
        finally:
            signal.alarm(0)

    return manager()


def _validate(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict) or not isinstance(data.get("code"), str):
        raise ValueError("code")
    tests = data.get("tests")
    if not isinstance(tests, list) or not all(
        isinstance(t, dict)
        and isinstance(t.get("step"), str)
        and t.get("kind") in ("visible", "hidden")
        and isinstance(t.get("source"), str)
        for t in tests
    ):
        raise ValueError("tests")
    params = data.get("params", {})
    limit = data.get("time_limit", DEFAULT_TIME_LIMIT)
    if not isinstance(params, dict) or type(limit) is not int or not 1 <= limit <= 60:
        raise ValueError("params/time_limit")
    budget = data.get("budget", DEFAULT_BUDGET)
    if type(budget) is not int or not 1 <= budget <= MAX_BUDGET:
        raise ValueError("budget")
    return {
        "code": data["code"],
        "tests": tests,
        "params": params,
        "time_limit": limit,
        "budget": budget,
    }


def _test_names(source: str) -> list[str] | None:
    """Fayldagi `test_*` funksiyalari (yuqori daraja, e'lon tartibida). Sintaksis xato — None."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return None
    names = [
        node.name
        for node in tree.body
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
        and node.name.startswith("test_")
    ]
    return list(dict.fromkeys(names))


# --- Bola jarayon: talaba kodi va testlar ---


def _background_left() -> bool:
    """Talaba kodi tugagach boshqa Python thread qolganmi (`threading` ham, `_thread` ham)."""
    return len(sys._current_frames()) > 1


def _clean_builtins() -> dict[str, Any]:
    """Talaba kodidan OLDIN olinadigan builtins nusxasi (#545, S-02).

    Talaba kodi umumiy `builtins` modulini o'zgartira oladi; test fayllari esa shu nusxa bilan
    yuklanadi va bajariladi — test manbasidagi nomlar (`abs`, `len` ...) talaba almashtirganiga
    bog'liq emas. Testlar chaqiradigan kutubxona kodi (numpy, sklearn) o'z modul globallari orqali
    jonli `builtins` ni ko'radi — bu qoldiq xavf (#496), `code_flags` belgilaydi.
    """
    return dict(builtins.__dict__)


def _run_test_file(
    spec: dict[str, Any], ns: dict[str, Any], params: Any, limit: int, clean: dict[str, Any]
) -> Any:
    # Har test fayliga yangi nusxa: bitta fayl ikkinchisiga ta'sir qilmaydi.
    module: dict[str, Any] = {"__name__": f"mlab_test_{spec['step']}", "__builtins__": dict(clean)}
    try:
        code = clean["compile"](spec["source"], f"<test:{spec['step']}>", "exec")
        clean["exec"](code, module)
    except BaseException:
        return None
    rows = []
    for name in spec["names"]:
        func = module.get(name)
        started = time.monotonic()
        passed, message = True, ""
        try:
            if not callable(func):
                raise RuntimeError("test funksiyasi topilmadi")
            with _limited(limit):
                func(ns, params)
        except _Timeout:
            passed, message = False, f"Vaqt tugadi ({limit} s)"
        except AssertionError as exc:
            passed, message = False, (str(exc) or "Natija kutilganidek emas")[:MAX_MESSAGE]
        except BaseException as exc:
            passed, message = False, _short(exc)
        rows.append(
            {"passed": passed, "message": message, "ms": int((time.monotonic() - started) * 1000)}
        )
    return rows


def _preload(jobs_fd: int) -> int:
    """Kutubxonalarni oldindan import qiladi (#727); ketgan vaqt, ms.

    `jobs_fd` da `go` (yoki EOF) paydo bo'lsa to'xtaydi — so'rov allaqachon kutyapti.
    Ogohlantirishlar (masalan, matplotlib keshi haqida) talaba chiqishiga qo'shilmaydi.
    """
    started = time.monotonic()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        for name in PRELOAD:
            if select.select([jobs_fd], [], [], 0)[0]:
                break
            # Xato bo'lsa talaba kodi o'zi import qilganda aniq xabar oladi.
            with contextlib.suppress(Exception):
                importlib.import_module(name)
    return int((time.monotonic() - started) * 1000)


def child(result_fd: int) -> int:
    reply = os.fdopen(result_fd, "w", encoding="utf-8")
    jobs = sys.stdin.buffer
    reply.write(json.dumps({"ready": True, "import_ms": _preload(jobs.fileno())}) + "\n")
    reply.flush()
    if not jobs.readline():  # `go` o'rniga EOF: ota kodsiz tugadi (bo'sh yoki noto'g'ri kirish)
        return 0
    data = json.loads(jobs.readline())
    clean = _clean_builtins()
    ns: dict[str, Any] = {"__name__": "__main__", "__builtins__": __builtins__}
    status: dict[str, Any] = {"status": "ok", "error": None}
    try:
        compiled = compile(data["code"], "<talaba>", "exec")
        with _limited(data["time_limit"]):
            exec(compiled, ns)  # noqa: S102 — izolyatsiyalangan konteyner, alohida jarayon (ADR-0007)
    except _Timeout:
        status = {"status": "code_error", "error": f"Vaqt tugadi ({data['time_limit']} s)"}
    except BaseException as exc:
        status = {"status": "code_error", "error": _student_error(exc, "<talaba>")}
    if status["status"] == "ok" and _background_left():
        status = {"status": "code_error", "error": BACKGROUND_ERROR}
    with contextlib.suppress(Exception):
        sys.stdout.flush()
        sys.stderr.flush()
    reply.write(json.dumps(status) + "\n")
    reply.flush()
    # Testlar paytidagi chiqish hech qayerga bormaydi (ota pipe'ni ham yopadi).
    sink = os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(sink, 1)
        os.dup2(sink, 2)
    finally:
        os.close(sink)  # #440: 1 va 2 nusxa oldi — asl FD ochiq qolmasin
    sys.stdout = sys.stderr = io.StringIO()
    for line in iter(jobs.readline, b""):
        job = json.loads(line)
        rows = _run_test_file(job, ns, data["params"], data["time_limit"], clean)
        reply.write(json.dumps({"nonce": job["nonce"], "rows": rows}) + "\n")
        reply.flush()
        sys.stdout.seek(0)
        sys.stdout.truncate()
    return 0


# --- Ota jarayon: testlar, natija kanali va tekshiruv ---


PR_SET_DUMPABLE = 4
PR_SET_CHILD_SUBREAPER = 36


def _harden_parent() -> None:
    """Otani bola jarayondan himoyalash (Linux `prctl`).

    - `PR_SET_DUMPABLE=0`: bir xil uid'dagi bola `/proc/<ota>/fd/1` (asl stdout), `/proc/<ota>/mem`
      (testlar manbasi) ga kira olmaydi va `ptrace` qila olmaydi (security-reviewer, #204).
    - `PR_SET_CHILD_SUBREAPER`: yetim nevaralar otaga biriktiriladi (fon jarayon tekshiruvi).
    """
    with contextlib.suppress(Exception):
        import ctypes  # faqat Linux'da kerak

        libc = ctypes.CDLL(None, use_errno=True)
        libc.prctl(PR_SET_DUMPABLE, 0, 0, 0, 0)
        libc.prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0)


class _Child:
    """Bola jarayon va uning uchta kanali: buyruqlar (stdin), chiqish (pipe), javoblar (pipe)."""

    def __init__(self) -> None:
        self.limit = DEFAULT_TIME_LIMIT
        self.deadline = float("inf")
        self.timed_out = False
        self.closed = False
        self.buffer = b""
        self.stdout = bytearray()
        self.stdout_total = 0
        self.import_ms = 0
        self.code_ms = 0
        self.tests_ms = 0
        self._spawn()

    def wait_ready(self) -> None:
        """`go` yuboradi va bola tayyor bo'lishini kutadi (#727).

        `_Broken` — bola javob bermadi yoki o'lgan: talaba kodi boshlanmagan, u aybdor emas.
        """
        self._send({"go": True})
        message = self.read(READY_LIMIT)
        import_ms = message.get("import_ms")
        # Iliq turganda bola o'lgan bo'lishi mumkin (xostda xotira yetmasa OOM-killer).
        if message.get("ready") is not True or self.buffer or self.proc.poll() is not None:
            raise _Broken("tayyor emas")
        self.import_ms = import_ms if type(import_ms) is int else 0

    def start(self, data: dict[str, Any]) -> None:
        """Talaba kodini beradi; vaqt va byudjet shu yerdan boshlanadi."""
        self.limit = data["time_limit"]
        # #547: butun topshiriq muddati — har `read` shundan oshmaydi (bola uni o'zgartira olmaydi).
        self.deadline = time.monotonic() + data["budget"]
        # #630: vaqt buyruqni yuborishdan OLDIN olinadi. Keyin olinsa, ota yuborgach kechiksa
        # (CPU raqobati), bola allaqachon ishlayotgan bo'ladi va to'liq `limit` ishlagan kod
        # `timed_out` belgisini olmaydi (AGR-04 cooldown o'tkazib yuboriladi).
        self.code_started = time.monotonic()
        self._send({"code": data["code"], "params": data["params"], "time_limit": self.limit})

    def _spawn(self) -> None:
        out_r, out_w = os.pipe()
        res_r, res_w = os.pipe()
        flags = ["-I"] if sys.flags.isolated else []
        self.proc = subprocess.Popen(  # noqa: S603 — o'zimiz, shell yo'q
            [sys.executable, *flags, "-u", os.path.abspath(__file__), "--child", str(res_w)],
            stdin=subprocess.PIPE,
            stdout=out_w,
            stderr=out_w,
            pass_fds=(res_w,),
            start_new_session=True,
        )
        os.close(out_w)
        os.close(res_w)
        self.out: int | None = out_r
        self.res = res_r

    def _send(self, message: dict[str, Any]) -> None:
        if self.proc.stdin is None:  # Popen(stdin=PIPE) — bo'lmaydi
            raise _Broken("stdin")
        try:
            self.proc.stdin.write(json.dumps(message).encode() + b"\n")
            self.proc.stdin.flush()
        except OSError as exc:
            raise _Broken from exc

    def _keep(self, chunk: bytes) -> None:
        self.stdout_total += len(chunk)
        room = MAX_STDOUT * 4 - len(self.stdout)
        if room > 0:
            self.stdout += chunk[:room]

    def _drain(self) -> None:
        """1-bosqich tugadi: pipe'dagi qolgan chiqishni olib, uni yopamiz."""
        if self.out is None:
            return
        os.set_blocking(self.out, False)
        with contextlib.suppress(BlockingIOError):
            while chunk := os.read(self.out, 65536):
                self._keep(chunk)
        os.close(self.out)
        self.out = None

    def read(self, seconds: float) -> dict[str, Any]:
        deadline = time.monotonic() + seconds
        by_budget = self.deadline < deadline
        deadline = min(deadline, self.deadline)
        while b"\n" not in self.buffer:
            left = deadline - time.monotonic()
            if left <= 0:
                self.timed_out = True
                raise _Broken("byudjet" if by_budget else "vaqt")
            fds = [self.res] + ([self.out] if self.out is not None else [])
            ready, _, _ = select.select(fds, [], [], left)
            if self.out is not None and self.out in ready:
                chunk = os.read(self.out, 65536)
                if chunk:
                    self._keep(chunk)
                else:
                    os.close(self.out)
                    self.out = None
            if self.res in ready:
                chunk = os.read(self.res, 65536)
                if not chunk:
                    raise _Broken("EOF")
                self.buffer += chunk
                if len(self.buffer) > MAX_REPLY:
                    raise _Broken("katta")
        line, self.buffer = self.buffer.split(b"\n", 1)
        try:
            message = json.loads(line)
        except ValueError as exc:
            raise _Broken("json") from exc
        if not isinstance(message, dict):
            raise _Broken("json")
        return message

    def code_status(self) -> dict[str, Any]:
        try:
            message = self.read(self.limit + GRACE)
        finally:
            took = time.monotonic() - self.code_started
            self.code_ms = int(took * 1000)
        # Ota o'lchaydi: bola "Vaqt tugadi" xabarini yashirsa ham vaqt tugagani ma'lum.
        if took >= self.limit:
            self.timed_out = True
        if self.out is not None:
            self._drain()
        if self.buffer:
            raise _Broken("ortiqcha")  # bitta javobdan keyin hech narsa bo'lmasligi kerak
        if message.get("status") not in ("ok", "code_error") or not isinstance(
            message.get("error"), str | None
        ):
            raise _Broken("status")
        if message["status"] == "ok" and self._foreign_processes():
            return {"status": "code_error", "error": BACKGROUND_ERROR}
        return message

    def _foreign_processes(self) -> bool:
        """Talaba `os.fork()` qilib tirik jarayon qoldirganmi.

        Tekshiriladi: bola sessiyasidagi yoki bolaning bolasi bo'lgan jarayonlar, hamda otaga
        qayta biriktirilganlar (ota — subreaper, `setsid` bilan qochganlar ham shu yerga tushadi).
        Zombi (tugagan, `wait` qilinmagan) hisobga olinmaydi.
        """
        me, pid = os.getpid(), self.proc.pid
        for entry in os.listdir("/proc"):
            if not entry.isdigit() or int(entry) in (me, pid):
                continue
            try:
                with open(f"/proc/{entry}/stat", "rb") as fh:
                    state, ppid, _pgrp, session = fh.read().rsplit(b")", 1)[1].split()[:4]
            except (OSError, ValueError):
                continue
            if state != b"Z" and (int(session) == pid or int(ppid) in (me, pid)):
                return True
        return False

    def run_file(self, spec: dict[str, Any], names: list[str]) -> list[dict[str, Any]] | None:
        nonce = secrets.token_hex(16)
        started = time.monotonic()  # #630: yuborishdan oldin (yuqoridagi `code_started` ga qarang)
        self._send({"nonce": nonce, "step": spec["step"], "source": spec["source"], "names": names})
        try:
            message = self.read(self.limit * max(1, len(names)) + GRACE)
        finally:
            took = time.monotonic() - started
            self.tests_ms += int(took * 1000)
        # #547: ota o'lchaydi — bola `_Timeout` ni yutib, "o'tdi" desa ham vaqt hisobga olinadi.
        # Kontent testlari fayl uchun `limit` dan ancha tez (eng sekin butun urinish ~6 s).
        if took >= self.limit:
            self.timed_out = True
        rows = message.get("rows")
        if message.get("nonce") != nonce or self.buffer:
            raise _Broken("nonce")
        if rows is None:
            return None  # test faylini bajarib bo'lmadi
        if not isinstance(rows, list) or len(rows) != len(names):
            raise _Broken("rows")
        for row in rows:
            if not (
                isinstance(row, dict)
                and isinstance(row.get("passed"), bool)
                and isinstance(row.get("message"), str)
                and type(row.get("ms")) is int
                and 0 <= row["ms"] <= (self.limit + GRACE) * 1000
            ):
                raise _Broken("row")
        return rows

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        with contextlib.suppress(OSError):
            os.killpg(self.proc.pid, signal.SIGKILL)
        if self.proc.stdin is not None:
            with contextlib.suppress(OSError):
                self.proc.stdin.close()
        self.proc.wait()
        for fd in (self.out, self.res):
            if fd is not None:
                with contextlib.suppress(OSError):
                    os.close(fd)

    def stdout_text(self) -> str:
        text = bytes(self.stdout).decode(errors="replace")
        if len(text) > MAX_STDOUT or self.stdout_total > len(self.stdout):
            return text[:MAX_STDOUT] + "\n…(qisqartirildi)"
        return text


def _rows_for(
    spec: dict[str, Any], names: list[str] | None, rows: list[dict[str, Any]] | None, failed: str
) -> list[dict[str, Any]]:
    """Bitta test faylining natija qatorlari. Nomi va (yashirin bo'lsa) xabarni ota qo'yadi."""
    base = {"step": spec["step"], "kind": spec["kind"]}
    if names is None or (rows is None and not failed):
        return [
            {**base, "name": "test fayli", "passed": False, "message": TEST_FILE_ERROR, "ms": 0}
        ]
    out = []
    for i, name in enumerate(names):
        row = rows[i] if rows is not None else {"passed": False, "message": failed, "ms": 0}
        out.append(
            {
                **base,
                "name": name,
                "passed": row["passed"],
                "message": row["message"][:MAX_MESSAGE],
                "ms": row["ms"],
            }
        )
    return out


def run(data: dict[str, Any], child_proc: _Child) -> dict[str, Any]:
    """Tayyor (`wait_ready`) bolada bitta topshiriq; tugagach bola o'ldiriladi."""
    specs = data["tests"]
    names = [_test_names(spec["source"]) for spec in specs]
    # Ko'rinadiganlar avval: yashirin test manbasi bolaga ko'rinadigan natijalardan keyin boradi.
    order = sorted(range(len(specs)), key=lambda i: specs[i]["kind"] == "hidden")
    rows: dict[int, list[dict[str, Any]] | None] = {}
    failed = ""
    budget_error = f"Vaqt tugadi (umumiy {data['budget']} s)"
    try:
        try:
            child_proc.start(data)
            status = child_proc.code_status()
        except _Broken as exc:
            # `_Timeout` ni yutib yuborgan kod — ota GRACE dan keyin to'xtatadi.
            error = {
                "vaqt": f"Vaqt tugadi ({data['time_limit']} s)",
                "byudjet": budget_error,
            }.get(str(exc), CHANNEL_ERROR)
            status = {"status": "code_error", "error": error}
        if status["status"] != "ok":
            failed = CODE_FAILED
        for i in order:
            file_names = names[i]
            if failed or file_names is None:
                continue
            try:
                rows[i] = child_proc.run_file(specs[i], file_names)
            except _Broken as exc:
                if str(exc) == "byudjet":
                    # Kanal buzilmagan: tugagan fayllar natijasi ishonchli, qolganlari o'tmagan.
                    status = {"status": "code_error", "error": budget_error}
                    failed = budget_error
                    continue
                status = {"status": "code_error", "error": CHANNEL_ERROR}
                failed = CHANNEL_ERROR
                rows.clear()  # buzilgan kanaldan kelgan oldingi natijalarga ham ishonmaymiz
    finally:
        child_proc.close()
    result: dict[str, Any] = {
        **status,
        "stdout": child_proc.stdout_text(),
        "timed_out": child_proc.timed_out,
        "tests": [],
    }
    hidden_n = 0
    for i, spec in enumerate(specs):
        file_rows = _rows_for(spec, names[i], rows.get(i), failed)
        if spec["kind"] == "hidden":
            for row in file_rows:
                if row["name"] != "test fayli":
                    hidden_n += 1
                    row["name"] = f"yashirin test {hidden_n}"
                    row["message"] = "" if row["passed"] else "O'tmadi"
                    row["ms"] = 0  # vaqt ham bola bergan qiymat — yashirin testda sizdirish kanali
        result["tests"].extend(file_rows)
    return result


def _encode(result: dict[str, Any]) -> bytes:
    payload = json.dumps(result, ensure_ascii=False).encode()
    if len(payload) > MAX_RESULT:
        result["stdout"] = "…(chiqish juda katta — qisqartirildi)"
        payload = json.dumps(result, ensure_ascii=False).encode()
    return payload


def main() -> int:
    started = time.monotonic()  # CLOCK_MONOTONIC konteyner va xostda bitta: launcher start vaqti
    _harden_parent()  # kirishni (testlarni) o'qishdan va bolani yaratishdan oldin
    out = sys.stdout.buffer
    child_proc = _Child()  # stdin'dan oldin: iliq konteynerda importlar so'rovgacha tugaydi (#727)
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT + 1)
        received = time.monotonic()
        try:
            if len(raw) > MAX_INPUT:
                raise ValueError("size")
            data = _validate(json.loads(raw))
        except ValueError as exc:
            out.write(json.dumps({"status": "bad_input", "error": str(exc)}).encode())
            out.flush()
            return 2
        try:
            child_proc.wait_ready()
        except _Broken:
            return 3
        ready_wait_ms = int((time.monotonic() - received) * 1000)
        result = run(data, child_proc)
    finally:
        child_proc.close()
    result["timings"] = {
        "started": started,
        "import_ms": child_proc.import_ms,
        "ready_wait_ms": ready_wait_ms,
        "code_ms": child_proc.code_ms,
        "tests_ms": child_proc.tests_ms,
    }
    out.write(_encode(result))
    out.flush()
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--child":
        sys.exit(child(int(sys.argv[2])))
    sys.exit(main())
