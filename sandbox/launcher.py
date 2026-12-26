"""sandbox-launcher (ADR-0007 2-band; AGR-03, I3-18a): Docker'ga kiradigan yagona xizmat.

Worker `POST /run` ga runner shartnomasidagi JSON yuboradi (`sandbox/runner.py`: code, params,
time_limit, budget, tests). Launcher har so'rov uchun yangi konteyner ishga tushiradi —
image va cheklovlar shu faylda qotirilgan, so'rov ularni o'zgartira olmaydi.
Kod va testlar konteynerga stdin orqali, natija — stdout'dagi JSON.

Iliq havza (#727): `SANDBOX_WARM_CONTAINERS` ta konteyner (default 1, 0 — o'chiq) oldindan
ko'tariladi, runner kutubxonalarni import qilib stdin'ni kutadi. So'rov kelsa payload shunga
beriladi. Har urinish baribir yangi konteynerda: ishdan keyin u o'chiriladi va yangisi isitiladi.
Cheklovlar bir xil.
RAM byudjeti o'zgarmaydi: ishlayotgan + iliq konteynerlar <= MAX_PARALLEL.
Har urinish vaqtlari `launcher.timings` logida (start, import, kod, testlar).

Javoblar (worker `apps/grading/sandbox.py: LauncherSandbox`):
- 200 + runner JSON — konteyner tugadi (talaba kodi xatosi ham shu yerda: `code_error`);
- 200 + `code_error` — 60 s, xotira chegarasi yoki juda katta chiqish (talaba kodi sababchi,
  qayta urinilmaydi);
- 503 — band (2 konteyner ishlayapti) yoki Docker ishlamayapti: worker keyinroq qayta urinadi;
- 400/404/405/411/413 — noto'g'ri so'rov;
- 401 — `Authorization: Bearer <SANDBOX_LAUNCHER_TOKEN>` yo'q yoki noto'g'ri (#490):
  tana o'qilmaydi, slot band qilinmaydi. `GET /healthz` token so'ramaydi.

`GET /healthz` — liveness (Docker'ga tegmaydi). `GET /healthz?deep=1` (#489, ADM-03) —
`docker version` (≤ 2 s; natija 5 s kesh — so'rovlar oqimi jarayon yaratmasin): 200 yoki 503.

Faqat stdlib. Ishga tushirish: `SANDBOX_IMAGE=mlab-sandbox:<versiya>
SANDBOX_LAUNCHER_TOKEN=<kamida 32 belgi> python launcher.py` (port 8080, faqat `sandbox` tarmog'i).
"""

from __future__ import annotations

import hmac
import json
import logging
import os
import subprocess
import sys
import threading
import time
import uuid
from collections import deque
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlsplit

MAX_INPUT = 2_000_000  # bayt: runner.MAX_INPUT bilan bir xil
MAX_OUTPUT = 512_000  # bayt: runner natijasi 256 KB gacha (ADR-0007) + zaxira
WALL_TIMEOUT = 60  # s: konteyner umri (ADR-0007)
JOIN_TIMEOUT = 5  # s: o'ldirilgan jarayonning stdin/stdout oqimlarini kutish (har biri)
REMOVE_TIMEOUT = 10  # s: javobdan oldin `docker rm -f`; oshsa — fonda qayta urinadi
REMOVE_RETRY_TIMEOUT = 30  # s: fondagi qayta urinish (javobni kechiktirmaydi)
# #410: `/run` javobining eng uzoq vaqti. Worker (`apps/grading/sandbox.py: LAUNCHER_TIMEOUT`)
# undan uzoq kutadi — cheksiz sikl infratuzilma xatosi (3 marta qayta) emas, `code_error` bo'ladi.
RESPONSE_BUDGET = WALL_TIMEOUT + 2 * JOIN_TIMEOUT + REMOVE_TIMEOUT
MAX_PARALLEL = 2  # ADR-0007: bir vaqtda 2 sandbox (RAM byudjeti 2 x 512 MB)
DOCKER = "docker"
PORT = 8080
REQUEST_TIMEOUT = 10  # s: so'rov tanasini o'qish uchun
DOCKER_HEALTH_TIMEOUT = 2  # s: worker `HEALTH_TIMEOUT` (3 s) dan kichik (#489)
DOCKER_HEALTH_TTL = 5  # s: deep healthz natijasi keshi
MAX_CONNECTIONS = 16  # bir vaqtdagi ulanishlar (2 ta ishlaydi, qolgani 503 oladi)
DEFAULT_WARM = 1  # #727: iliq konteynerlar soni (SANDBOX_WARM_CONTAINERS)
RUNNER_NOT_READY = 3  # runner chiqish kodi: bola tayyor bo'lmadi, talaba kodi boshlanmagan (#727)
MAX_TIMING_MS = 600_000  # logga yoziladigan vaqtning yuqori chegarasi (runner qiymati tekshiriladi)
TOKEN_MIN_LENGTH = 32  # #490: `secrets.token_urlsafe(32)` → 43 belgi

# ADR-0007 2-band — `sandbox/tests/test_image_attacks.py` dagi LIMITS bilan aynan bir xil
# (test tekshiradi). /tmp — konteyner ichidagi tmpfs, xostniki emas.
LIMITS = (
    "--network", "none",
    "--read-only",
    "--tmpfs", "/tmp:size=64m,noexec",  # noqa: S108
    "--user", "10003:10003",
    "--memory", "512m", "--memory-swap", "512m",
    "--cpus", "1",
    "--pids-limit", "64",
    "--cap-drop", "ALL",
    "--security-opt", "no-new-privileges",
    "--ulimit", "nofile=64",
)  # fmt: skip

logger = logging.getLogger("sandbox.launcher")


class Busy(Exception):
    """Bo'sh joy yo'q — 503."""


class DockerUnavailable(Exception):
    """Docker CLI yoki daemon ishlamadi — 503 (infratuzilma xatosi)."""


def _code_error(message: str, *, timed_out: bool = False) -> dict[str, Any]:
    # Worker `_valid_result`: status ok|code_error va tests ro'yxati — bo'sh ro'yxat 0 ball beradi.
    # `timed_out` (#547) — worker ketma-ket vaqt tugashiga cooldown beradi.
    return {
        "status": "code_error",
        "error": message,
        "stdout": "",
        "timed_out": timed_out,
        "tests": [],
    }


def _ms(value: Any) -> int | None:
    """Runner bergan vaqt logga faqat mantiqiy butun son bo'lsa yoziladi."""
    return value if type(value) is int and 0 <= value <= MAX_TIMING_MS else None


class _Container:
    """Bitta `docker run` jarayoni. Ishga tushgach payload'ni kutadi, faqat bir marta beriladi."""

    def __init__(self, command: list[str], name: str) -> None:
        self.name = name
        self.started = time.monotonic()
        self.chunks: list[bytes] = []
        self.overflow = threading.Event()
        self.writer: threading.Thread | None = None
        self.proc = subprocess.Popen(  # noqa: S603 — argumentlar qotirilgan, shell yo'q
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        self.reader = threading.Thread(target=self._read, daemon=True)
        try:
            self.reader.start()
        except RuntimeError:  # oqim ochib bo'lmadi (pids/xotira) — CLI yetim qolmasin
            self.proc.kill()
            self.proc.wait()
            for stream in (self.proc.stdin, self.proc.stdout):
                if stream is not None:
                    stream.close()
            raise

    def alive(self) -> bool:
        return self.proc.poll() is None

    def _read(self) -> None:
        assert self.proc.stdout is not None  # noqa: S101
        size = 0
        while chunk := self.proc.stdout.read(65536):
            size += len(chunk)
            if size > MAX_OUTPUT:
                self.overflow.set()
                self.proc.kill()
                return
            self.chunks.append(chunk)

    def feed(self, payload: bytes) -> None:
        def write() -> None:
            # Alohida oqimda: CLI yoki daemon osilib qolsa ham vaqt chegarasi ishlaydi.
            try:
                assert self.proc.stdin is not None  # noqa: S101
                self.proc.stdin.write(payload)
                self.proc.stdin.close()
            except OSError:
                pass  # konteyner stdin'ni o'qimay tugadi — natija `_collect` da

        self.writer = threading.Thread(target=write, daemon=True)
        self.writer.start()

    def wait(self, timeout: float) -> bool:
        """Tugashini kutadi; vaqt tugasa CLI o'ldiriladi va True qaytadi."""
        timed_out = False
        try:
            self.proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            self.proc.kill()
            self.proc.wait()
        self.reader.join(timeout=JOIN_TIMEOUT)
        if self.writer is not None:
            self.writer.join(timeout=JOIN_TIMEOUT)
        elif self.proc.stdin is not None:  # payload berilmagan (o'lgan iliq konteyner)
            self.proc.stdin.close()
        if self.proc.stdout is not None:
            self.proc.stdout.close()
        return timed_out


class Launcher:
    def __init__(
        self,
        image: str,
        docker: str = DOCKER,
        wall_timeout: float = WALL_TIMEOUT,
        warm: int = 0,
    ) -> None:
        if not image or any(c.isspace() for c in image) or image.startswith("-"):
            raise ValueError("SANDBOX_IMAGE noto'g'ri yoki berilmagan")
        if not 0 <= warm <= MAX_PARALLEL:
            raise ValueError(f"SANDBOX_WARM_CONTAINERS 0..{MAX_PARALLEL} oralig'ida bo'lishi kerak")
        self.image = image
        self.docker = docker
        self.wall_timeout = wall_timeout
        self.remove_timeout: float = REMOVE_TIMEOUT
        self.remove_retry_timeout: float = REMOVE_RETRY_TIMEOUT
        self.slots = threading.BoundedSemaphore(MAX_PARALLEL)
        self.warm = warm
        self._pool_lock = threading.Lock()  # `_pool` va `_running` faqat shu qulf ostida
        self._pool: deque[_Container] = deque()  # payload kutayotgan iliq konteynerlar
        self._running = 0  # payload olgan yoki hali o'chirilmagan konteynerlar (RAM hisobi)
        self._health_lock = threading.Lock()
        self._health: tuple[float, bool] | None = None  # (monotonic vaqt, natija)

    def command(self, name: str) -> list[str]:
        return [
            self.docker, "run", "--rm", "-i", "--name", name, "--label", "mlab.sandbox=1",
            *LIMITS, self.image,
        ]  # fmt: skip

    def run(self, payload: bytes) -> dict[str, Any]:
        if not self.slots.acquire(blocking=False):
            raise Busy
        try:
            return self.run_reserved(payload)
        finally:
            self.slots.release()

    def run_reserved(self, payload: bytes) -> dict[str, Any]:
        """Joy (`slots`) chaqiruvchi tomonidan olingan."""
        return self._run(payload)

    def _start(self) -> _Container:
        name = f"mlab-sbx-{uuid.uuid4().hex}"
        return _Container(self.command(name), name)

    def refill(self) -> None:
        """Iliq havzani to'ldiradi (#727); joy bo'lmasa yoki Docker ishlamasa — keyingi safar."""
        with self._pool_lock:
            while len(self._pool) < self.warm and self._running + len(self._pool) < MAX_PARALLEL:
                try:
                    self._pool.append(self._start())
                except (OSError, RuntimeError) as exc:
                    logger.warning(
                        json.dumps({"event": "launcher.warm_failed", "reason": type(exc).__name__})
                    )
                    return

    def _take(self) -> tuple[_Container, bool]:
        """(konteyner, iliqmi). O'lgan iliq konteyner (Docker qayta ishga tushgan) tashlanadi."""
        dead: list[_Container] = []
        container: _Container | None = None
        with self._pool_lock:
            self._running += 1  # sovuq start ham hisobda: `refill` chegaradan oshirmasin
            while self._pool and container is None:
                candidate = self._pool.popleft()
                if candidate.alive():
                    container = candidate
                else:
                    dead.append(candidate)
                    self._running += 1  # o'chirilgani tasdiqlanguncha hisobda (`_discard`)
        for old in dead:
            logger.warning(
                json.dumps({"event": "launcher.warm_dead", "returncode": old.proc.returncode})
            )
            threading.Thread(target=self._discard, args=(old,), daemon=True).start()
        if container is not None:
            return container, True
        try:
            return self._start(), False
        except (OSError, RuntimeError) as exc:
            self._done()
            raise DockerUnavailable(type(exc).__name__) from exc

    def _discard(self, container: _Container) -> None:
        container.wait(self.remove_timeout)
        self._remove_later(container.name)

    def _remove_later(self, name: str) -> None:
        """Fonda qayta o'chirish: shu tugaguncha konteyner RAM hisobida, yangisi isitilmaydi."""
        self._remove(name, self.remove_retry_timeout)
        self._done()
        self.refill()

    def _done(self) -> None:
        with self._pool_lock:
            self._running -= 1

    def _run(self, payload: bytes) -> dict[str, Any]:
        asked = time.monotonic()
        container, warm = self._take()
        try:
            container.feed(payload)
            timed_out = container.wait(self.wall_timeout)
        finally:
            # CLI o'ldirilsa ham konteyner ishlashda davom etishi mumkin —
            # har holatda majburan o'chiramiz. Daemon sekin bo'lsa javob kutmaydi (#410):
            # qayta urinish fonda, qolgani — keyingi ishga tushishdagi `reap()`.
            if self._remove(container.name, self.remove_timeout):
                self._done()
                self.refill()
            else:
                threading.Thread(
                    target=self._remove_later, args=(container.name,), daemon=True
                ).start()
        result = self._collect(container, timed_out)
        timings = result.pop("timings", None)  # worker'ga kerak emas (yashirin testlar vaqti)
        self._log_timings(container, warm, asked, timings if isinstance(timings, dict) else {})
        return result

    def _log_timings(
        self, container: _Container, warm: bool, asked: float, timings: dict[str, Any]
    ) -> None:
        """#727: bitta urinish vaqtlari, ms. Iliq konteynerda start va import so'rovdan oldin."""
        started = timings.get("started")
        # CLOCK_MONOTONIC xost va konteynerda bitta (Docker vaqt namespace'ini ajratmaydi).
        start_ms = int((started - container.started) * 1000) if type(started) is float else None
        logger.info(
            json.dumps(
                {
                    "event": "launcher.timings",
                    "warm": warm,
                    "total_ms": int((time.monotonic() - asked) * 1000),
                    "start_ms": _ms(start_ms),
                    **{
                        key: _ms(timings.get(key))
                        for key in ("import_ms", "ready_wait_ms", "code_ms", "tests_ms")
                    },
                }
            )
        )

    def _collect(self, container: _Container, timed_out: bool) -> dict[str, Any]:
        returncode = container.proc.returncode
        if timed_out:
            return _code_error(
                f"Vaqt chegarasi ({int(self.wall_timeout)} s) tugadi", timed_out=True
            )
        if container.overflow.is_set():
            return _code_error("Chiqish juda katta")
        if returncode == 125:  # `docker run` o'zi ishlamadi (daemon, image)
            raise DockerUnavailable("docker run: 125")
        if returncode == RUNNER_NOT_READY:  # talaba kodi boshlanmagan — worker qayta urinadi
            raise DockerUnavailable("runner: not ready")
        try:
            data = json.loads(b"".join(container.chunks))
        except (ValueError, RecursionError):  # chuqur ichma-ich `[[[...` — RecursionError
            data = None
        # Runner faqat 0 (natija) yoki 2 (bad_input) bilan tugaydi. Boshqa kod bilan kelgan JSON —
        # ota o'ldirilgan (talaba kodi tomonidan), stdout'ni u yozmagan bo'lishi mumkin (#204).
        if isinstance(data, dict) and returncode in (0, 2):
            return data
        if returncode == 137:
            return _code_error("Sandbox to'xtatildi (xotira chegarasi — 512 MB)")
        return _code_error("Sandbox natija bermadi")

    def docker_ok(self) -> bool:
        """#489: Docker daemon javob beradimi (`docker version`); natija TTL keshda."""
        with self._health_lock:
            now = time.monotonic()
            if self._health is not None and now - self._health[0] < DOCKER_HEALTH_TTL:
                return self._health[1]
            try:
                ok = (
                    subprocess.run(  # noqa: S603
                        [self.docker, "version", "--format", "{{.Server.Version}}"],
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=DOCKER_HEALTH_TIMEOUT,
                        check=False,
                    ).returncode
                    == 0
                )
            except (OSError, subprocess.TimeoutExpired):
                ok = False
            self._health = (time.monotonic(), ok)
            return ok

    def reap(self) -> None:
        """Ishga tushganda: oldingi jarayondan qolgan sandbox konteynerlarini o'chiradi."""
        try:
            ids = subprocess.run(  # noqa: S603
                [self.docker, "ps", "-aq", "--filter", "label=mlab.sandbox=1"],
                capture_output=True,
                timeout=30,
                check=False,
            ).stdout.split()
        except (OSError, subprocess.TimeoutExpired):
            return
        for container in ids:
            self._remove(container.decode(), self.remove_retry_timeout)

    def _remove(self, name: str, timeout: float) -> bool:
        try:
            done = subprocess.run(  # noqa: S603
                [self.docker, "rm", "-f", name],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=timeout,
                check=False,
            )
            # Yo'q konteyner — maqsadga yetilgan (`--rm` allaqachon o'chirgan).
            if done.returncode != 0 and b"no such container" not in done.stderr.lower():
                raise OSError("docker rm")
        except (OSError, subprocess.TimeoutExpired):
            logger.warning(json.dumps({"event": "launcher.remove_failed", "container": name}))
            return False
        return True


def check_token(token: str) -> bytes:
    """#490: `SANDBOX_LAUNCHER_TOKEN` tekshiruvi (fail fast) — worker `prod.py` bilan bir xil qoida.

    Kamida 32 belgi, faqat ko'rinadigan ASCII (`!`..`~`): bo'shliq va boshqaruv belgilari yo'q.
    """
    if len(token) < TOKEN_MIN_LENGTH or not all("!" <= c <= "~" for c in token):
        raise ValueError(
            f"SANDBOX_LAUNCHER_TOKEN berilmagan, {TOKEN_MIN_LENGTH} belgidan qisqa "
            "yoki ko'rinmas/ASCII bo'lmagan belgili"
        )
    return f"Bearer {token}".encode("ascii")


def warm_count(value: str) -> int:
    """#727: `SANDBOX_WARM_CONTAINERS` — bo'sh bo'lsa default, butun son bo'lmasa ValueError."""
    if not value.strip():
        return DEFAULT_WARM
    try:
        return int(value)
    except ValueError:
        raise ValueError("SANDBOX_WARM_CONTAINERS butun son bo'lishi kerak") from None


def make_handler(launcher: Launcher, token: str) -> type[BaseHTTPRequestHandler]:
    # Boshqa konteynerdagi SSRF/RCE `POST /run` bilan slotlarni band qila olmasin (#490).
    expected = check_token(token)

    class Handler(BaseHTTPRequestHandler):
        server_version = "mlab-launcher"
        sys_version = ""
        timeout = REQUEST_TIMEOUT  # sekin mijoz (slowloris) ulanishni cheksiz ushlab turmasin

        def _send(self, status: HTTPStatus, body: dict[str, Any]) -> None:
            # Juftsiz surrogat (talaba chiqishida, JSON'da ruxsat) UTF-8'da yo'q —
            # `\udXXX` escape bo'lib qoladi (#167).
            data = json.dumps(body, ensure_ascii=False).encode("utf-8", "backslashreplace")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            if status == HTTPStatus.SERVICE_UNAVAILABLE:
                self.send_header("Retry-After", "5")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            url = urlsplit(self.path)
            if url.path == "/healthz" and parse_qs(url.query).get("deep") == ["1"]:
                if launcher.docker_ok():
                    self._send(HTTPStatus.OK, {"status": "ok", "docker": "ok"})
                else:
                    logger.error(json.dumps({"event": "launcher.docker_unhealthy"}))
                    self._send(
                        HTTPStatus.SERVICE_UNAVAILABLE, {"status": "error", "docker": "unavailable"}
                    )
            elif self.path == "/healthz":
                self._send(HTTPStatus.OK, {"status": "ok"})
            elif self.path == "/run":
                self._send(HTTPStatus.METHOD_NOT_ALLOWED, {"error": "method"})
            else:
                self._send(HTTPStatus.NOT_FOUND, {"error": "not_found"})

        def _authorized(self) -> bool:
            given = self.headers.get("Authorization", "")
            # Doimiy vaqtli taqqoslash (timing orqali tokenni taxmin qilib bo'lmasin).
            return hmac.compare_digest(given.encode("utf-8", "surrogateescape"), expected)

        def do_POST(self) -> None:
            if self.path != "/run":
                self._send(HTTPStatus.NOT_FOUND, {"error": "not_found"})
                return
            # Tokensiz so'rov — tana o'qilmaydi, slot olinmaydi (#490).
            # Sarlavha qiymati logga yozilmaydi.
            if not self._authorized():
                self.close_connection = True
                logger.warning(json.dumps({"event": "launcher.unauthorized"}))
                self._send(HTTPStatus.UNAUTHORIZED, {"error": "unauthorized"})
                return
            length = self.headers.get("Content-Length")
            if length is None or not length.isdigit():
                self._send(HTTPStatus.LENGTH_REQUIRED, {"error": "length"})
                return
            if int(length) > MAX_INPUT:
                self.close_connection = True
                self._send(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "size"})
                return
            # Joy bo'lmasa — tanani o'qimasdan 503 (band launcher xotirasini to'ldirmaymiz).
            if not launcher.slots.acquire(blocking=False):
                self.close_connection = True
                # #488: worker busy'ni urinish sanamaydi — launcher tomonda ko'rinsin.
                logger.warning(json.dumps({"event": "launcher.busy"}))
                self._send(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "busy"})
                return
            try:
                self._run(int(length))
            finally:
                launcher.slots.release()

        def _run(self, length: int) -> None:
            try:
                raw = self.rfile.read(length)
            except OSError:  # vaqt chegarasi yoki uzilish
                self.close_connection = True
                return
            try:
                data = json.loads(raw)
            except (ValueError, RecursionError):
                data = None
            if not isinstance(data, dict) or not isinstance(data.get("code"), str):
                self._send(HTTPStatus.BAD_REQUEST, {"error": "bad_json"})
                return
            started = time.monotonic()
            try:
                result = launcher.run_reserved(raw)
                status, body, outcome = HTTPStatus.OK, result, str(result.get("status"))[:32]
            except DockerUnavailable as exc:
                logger.error(
                    json.dumps({"event": "launcher.docker_unavailable", "reason": str(exc)})
                )
                status, body = HTTPStatus.SERVICE_UNAVAILABLE, {"error": "docker_unavailable"}
                outcome = "docker_unavailable"
            except Exception as exc:  # bizning xato: 500, worker qayta urinadi
                logger.exception(
                    json.dumps({"event": "launcher.internal_error", "type": type(exc).__name__})
                )
                status, body, outcome = (
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    {"error": "internal"},
                    ("internal_error"),
                )
            # Log javobdan OLDIN: worker javobni olganda yozuv allaqachon bor (tartib aniq).
            # Kod va testlar logga yozilmaydi (yashirin testlar — AGR-05).
            logger.info(
                json.dumps(
                    {
                        "event": "launcher.run",
                        "outcome": outcome,
                        "duration_ms": int((time.monotonic() - started) * 1000),
                        "bytes": len(raw),
                    }
                )
            )
            self._send(status, body)

        def log_message(self, format: str, *args: Any) -> None:
            return  # standart access log o'rniga yuqoridagi strukturali log

    return Handler


class LimitedServer(ThreadingHTTPServer):
    """Bir vaqtda ko'pi bilan MAX_CONNECTIONS ulanish (har biri oqim); ortig'i darhol yopiladi."""

    daemon_threads = True

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.connections = threading.BoundedSemaphore(MAX_CONNECTIONS)

    def process_request(self, request: Any, client_address: Any) -> None:
        if not self.connections.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.connections.release()
            raise

    def process_request_thread(self, request: Any, client_address: Any) -> None:
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.connections.release()


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    try:
        launcher = Launcher(
            os.environ.get("SANDBOX_IMAGE", ""),
            warm=warm_count(os.environ.get("SANDBOX_WARM_CONTAINERS", "")),
        )
        handler = make_handler(launcher, os.environ.get("SANDBOX_LAUNCHER_TOKEN", ""))
    except ValueError as exc:
        logger.error(json.dumps({"event": "launcher.config_error", "reason": str(exc)}))
        return 2
    launcher.reap()
    launcher.refill()
    server = LimitedServer(("0.0.0.0", PORT), handler)  # noqa: S104 — `sandbox` tarmog'i, token
    logger.info(
        json.dumps(
            {
                "event": "launcher.start",
                "port": PORT,
                "image": launcher.image,
                "warm": launcher.warm,
            }
        )
    )
    server.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
