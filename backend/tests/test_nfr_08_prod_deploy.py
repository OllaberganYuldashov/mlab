"""NFR-08 (R0-15): prod konteynerlari va compose — xavfsizlik va resurs qoidalari.

Docker daemon bulut CI'da yo'q: image build o'rniga konfiguratsiya qoidalari tekshiriladi;
`docker compose config` — qo'shimcha qo'lda qadam (docs/learn/server.md).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = yaml.safe_load((ROOT / "deploy" / "compose.prod.yaml").read_text(encoding="utf-8"))
SERVICES: dict[str, dict[str, Any]] = COMPOSE["services"]


def test_nfr_08_only_caddy_publishes_ports() -> None:
    published = {name for name, svc in SERVICES.items() if svc.get("ports")}
    assert published == {"caddy"}
    assert sorted(SERVICES["caddy"]["ports"]) == ["443:443", "80:80"]


def test_adm_04_548_memory_limits_leave_500mb_for_os() -> None:
    # NFR-18: uzoq ishlaydigan servislar + 2 ta sandbox konteyneri (2 x 512 MB) <= 3,5 GB.
    # migrate va sandbox-image darhol tugaydi, hisobga kirmaydi.
    transient = {"migrate", "sandbox-image"}
    total = sum(mb(svc["mem_limit"]) for n, svc in SERVICES.items() if n not in transient)
    assert total + 2 * 512 <= 3584, total


@pytest.mark.parametrize("name", sorted(SERVICES))
def test_adm_04_548_every_service_rotates_logs(name: str) -> None:
    logging = SERVICES[name].get("logging")
    assert logging, f"{name}: logging yo'q"
    assert logging["driver"] == "json-file"
    assert logging["options"] == {"max-size": "20m", "max-file": "5"}


@pytest.mark.parametrize("name", sorted(SERVICES))
def test_nfr_08_every_service_has_memory_limit(name: str) -> None:
    assert SERVICES[name].get("mem_limit"), f"{name}: mem_limit yo'q"


def mb(value: str) -> int:
    match = re.fullmatch(r"(\d+)([mg])", value)
    assert match, value
    return int(match.group(1)) * (1024 if match.group(2) == "g" else 1)


def test_nfr_08_memory_budget_fits_4gb() -> None:
    always_on = ("db", "redis", "web", "caddy")
    assert sum(mb(SERVICES[n]["mem_limit"]) for n in always_on) <= 2560  # 1.5 GB zaxira I3 uchun


@pytest.mark.parametrize("name", ["db", "redis", "web", "caddy"])
def test_nfr_08_long_running_services_have_healthcheck_and_restart(name: str) -> None:
    assert SERVICES[name].get("healthcheck"), name
    assert SERVICES[name]["restart"] == "unless-stopped"


@pytest.mark.parametrize("name", ["migrate", "web", "caddy"])
def test_nfr_08_app_containers_drop_capabilities(name: str) -> None:
    assert SERVICES[name]["cap_drop"] == ["ALL"]
    assert "no-new-privileges:true" in SERVICES[name]["security_opt"]


def test_nfr_08_web_is_read_only_and_waits_for_migrations() -> None:
    web = SERVICES["web"]
    assert web["read_only"] is True
    assert web["depends_on"]["migrate"]["condition"] == "service_completed_successfully"
    assert SERVICES["migrate"]["restart"] == "no"


def test_nfr_08_no_literal_secrets_in_compose() -> None:
    text = (ROOT / "deploy" / "compose.prod.yaml").read_text(encoding="utf-8")
    # Secret'lar faqat ${VAR:?...} orqali majburiy; literal parol/kalit yo'q.
    for var in (
        "SECRET_KEY",
        "POSTGRES_PASSWORD",
        "ALLOWED_HOSTS",
        "CSRF_TRUSTED_ORIGINS",
        "SANDBOX_LAUNCHER_TOKEN",
    ):
        assert f"${{{var}:?" in text, f"{var} majburiy emas"
    assert not re.search(r"(PASSWORD|SECRET_KEY):\s+[A-Za-z0-9]{8,}\s*$", text, re.MULTILINE)


def test_nfr_08_trusted_proxy_count_defaults_to_one() -> None:
    assert COMPOSE["x-backend-env"]["TRUSTED_PROXY_COUNT"] == "${TRUSTED_PROXY_COUNT:-1}"


# --- #544 (S-05, S-04): tarmoqlar ajratilgan, tashqi chiqish faqat kerakli servislarda ---
# data (internal): db, redis va ilova; edge (internal): caddy ↔ web;
# egress: faqat Gemini'ni chaqiradigan web; public: faqat caddy (80/443 portlari va ACME);
# sandbox (internal): worker/web ↔ launcher.
EXPECTED_NETWORKS = {
    "db": ["data"],
    "redis": ["data"],
    "migrate": ["data"],
    "web": ["data", "edge", "egress", "sandbox"],
    "worker": ["data", "sandbox"],
    "beat": ["data"],
    "caddy": ["edge", "public"],
    "sandbox-launcher": ["sandbox"],
}


def _networks(name: str) -> list[str]:
    return list(SERVICES[name].get("networks") or [])


def test_nfr_08_544_internal_networks_have_no_egress() -> None:
    networks = COMPOSE["networks"]
    assert set(networks) == {"data", "edge", "egress", "public", "sandbox"}
    for name in ("data", "edge", "sandbox"):
        assert networks[name] == {"internal": True}, f"{name}: internal: true emas"
    # Tashqi chiqishi bor tarmoqlar — faqat egress (web → Gemini) va public (caddy).
    for name in ("egress", "public"):
        assert not networks[name].get("internal")
        # docs/learn/server.md dagi iptables qoidalari ko'prik nomiga tayanadi.
        assert networks[name]["driver_opts"] == {"com.docker.network.bridge.name": f"mlab-{name}"}


@pytest.mark.parametrize("name", sorted(EXPECTED_NETWORKS))
def test_nfr_08_544_service_networks(name: str) -> None:
    assert _networks(name) == EXPECTED_NETWORKS[name]


def test_nfr_08_544_only_web_and_caddy_can_reach_internet() -> None:
    internal = {n for n, cfg in COMPOSE["networks"].items() if (cfg or {}).get("internal")}
    with_egress = {
        name
        for name, svc in SERVICES.items()
        if svc.get("network_mode") != "none" and set(svc.get("networks") or []) - internal
    }
    assert with_egress == {"web", "caddy"}
    on_egress = {n for n, s in SERVICES.items() if "egress" in (s.get("networks") or [])}
    assert on_egress == {"web"}  # Gemini'ni faqat web chaqiradi (apps/tutor/providers.py)
    on_public = {n for n, s in SERVICES.items() if "public" in (s.get("networks") or [])}
    assert on_public == {"caddy"}


def test_nfr_08_database_and_redis_are_internal_only() -> None:
    for name in ("db", "redis"):
        assert _networks(name) == ["data"]
    assert "data" not in _networks("caddy")  # eshik bazaga va Redis'ga yeta olmaydi


def test_nfr_08_544_redis_requires_password() -> None:
    redis = SERVICES["redis"]
    # Parol argv'da emas: `sh -c` uni konteyner muhitidan oladi (`$$` — compose interpolatsiyasiz).
    assert redis["command"][:2] == ["sh", "-c"]
    assert '--requirepass "$$REDIS_PASSWORD"' in redis["command"][2]
    assert "--appendonly yes" in redis["command"][2]
    # Rasmiy image entrypoint'i orqali — aks holda redis root bo'lib ishlaydi.
    assert redis["command"][2].startswith("exec docker-entrypoint.sh redis-server ")
    assert redis["environment"]["REDIS_PASSWORD"].startswith("${REDIS_PASSWORD:?")
    # redis-cli parolni REDISCLI_AUTH dan oladi — healthcheck parol bilan (argv'da ko'rinmaydi).
    assert redis["environment"]["REDISCLI_AUTH"].startswith("${REDIS_PASSWORD:?")
    assert "redis-cli" in " ".join(redis["healthcheck"]["test"])
    assert "-a" not in redis["healthcheck"]["test"]
    url = COMPOSE["x-backend-env"]["REDIS_URL"]
    assert re.fullmatch(r"redis://:\$\{REDIS_PASSWORD:\?[^}]*\}@redis:6379/0", url), url


def test_agr_03_490_only_worker_and_web_reach_launcher() -> None:
    # #490: launcher alohida tarmoqda (tashqi chiqishsiz); `/run` — worker, `/healthz` — web.
    on_sandbox = {n for n, s in SERVICES.items() if "sandbox" in (s.get("networks") or [])}
    assert on_sandbox == {"worker", "web", "sandbox-launcher"}
    assert _networks("sandbox-launcher") == ["sandbox"]


def test_agr_03_544_launcher_token_only_in_worker_and_launcher() -> None:
    # #544 (S-04): `POST /run` tokeni faqat uni ishlatadiganlarda — web, beat, migrate'da yo'q.
    token = "${SANDBOX_LAUNCHER_TOKEN:?SANDBOX_LAUNCHER_TOKEN kerak}"
    assert "SANDBOX_LAUNCHER_TOKEN" not in COMPOSE["x-backend-env"]
    holders = {
        name
        for name, svc in SERVICES.items()
        if "SANDBOX_LAUNCHER_TOKEN" in (svc.get("environment") or {})
    }
    assert holders == {"worker", "sandbox-launcher"}
    assert SERVICES["worker"]["environment"]["SANDBOX_LAUNCHER_TOKEN"] == token
    assert SERVICES["sandbox-launcher"]["environment"]["SANDBOX_LAUNCHER_TOKEN"] == token
    # Worker tokensiz ishga tushmasin (prod.py, fail fast); qolgan backend env — umumiy.
    assert SERVICES["worker"]["environment"]["MLAB_PROCESS"] == "worker"
    for key, value in COMPOSE["x-backend-env"].items():
        assert SERVICES["worker"]["environment"][key] == value


def test_agr_02_727_warm_sandbox_is_configurable_and_follows_image() -> None:
    launcher = SERVICES["sandbox-launcher"]
    assert launcher["environment"]["SANDBOX_WARM_CONTAINERS"] == "${SANDBOX_WARM_CONTAINERS:-1}"
    # Image yangilansa launcher qayta ishga tushadi: iliq konteyner eski runner bilan baholamasin.
    assert launcher["depends_on"]["sandbox-image"]["restart"] is True


@pytest.mark.parametrize("dockerfile", ["backend/Dockerfile", "frontend/Dockerfile"])
def test_nfr_08_images_run_as_non_root(dockerfile: str) -> None:
    lines = (ROOT / dockerfile).read_text(encoding="utf-8").splitlines()
    users = [ln.split()[1] for ln in lines if ln.startswith("USER ")]
    assert users, "USER yo'q — root bo'lib ishlaydi"
    assert users[-1] not in {"root", "0"}


def test_nfr_08_backend_image_installs_from_lockfile_without_dev_deps() -> None:
    text = (ROOT / "backend" / "Dockerfile").read_text(encoding="utf-8")
    assert "uv sync --frozen --no-dev" in text
    assert "FROM python:" in text
    assert text.count("FROM ") == 2  # multi-stage


def test_nfr_08_caddyfile_security_headers_and_spa_fallback() -> None:
    text = (ROOT / "deploy" / "Caddyfile").read_text(encoding="utf-8")
    for header in (
        "Strict-Transport-Security",
        "X-Content-Type-Options",
        "X-Frame-Options",
        "Content-Security-Policy",
        "Referrer-Policy",
    ):
        assert header in text, header
    assert "try_files {path} /index.html" in text
    assert "admin off" in text
    hsts = next(
        ln for ln in text.splitlines() if ln.strip().startswith("Strict-Transport-Security")
    )
    assert "includeSubDomains" not in hsts  # domen ma'lum bo'lgunga qadar (SRS 12)
    assert "{$SITE_ADDRESS::80}" in text


def test_nfr_08_dockerignore_excludes_secrets() -> None:
    lines = (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()
    for entry in (".env", ".env.*", ".git"):
        assert entry in lines


def test_acc_05_websocket_routed_to_django_with_small_frame_limit() -> None:
    caddy = (ROOT / "deploy" / "Caddyfile").read_text(encoding="utf-8")
    matcher = next(ln for ln in caddy.splitlines() if ln.strip().startswith("@backend"))
    assert "/ws/*" in matcher
    dockerfile = (ROOT / "backend" / "Dockerfile").read_text(encoding="utf-8")
    assert '"--ws-max-size", "65536"' in dockerfile


def test_nfr_17_uvicorn_access_log_disabled() -> None:
    """Uvicorn access log'i JsonFormatter'dan o'tmaydi va `/api/join/<token>` ni ochiq
    yozardi (I1-15); so'rov logi Django `request.finished` qatorida (yo'l `safe_path` bilan)."""
    dockerfile = (ROOT / "backend" / "Dockerfile").read_text(encoding="utf-8")
    assert '"--no-access-log"' in dockerfile


def test_lab_03_caddy_serves_pyodide_with_wasm_csp_matching_preview() -> None:
    """ADR-0006: prod CSP = Vite preview CSP (e2e Pyodide'ni shu siyosatda sinaydi).

    `/pyodide/` — abadiy kesh va SPA fallback'siz.
    """
    import re

    caddy = (ROOT / "deploy" / "Caddyfile").read_text(encoding="utf-8")
    vite = (ROOT / "frontend" / "vite.config.ts").read_text(encoding="utf-8")
    prod = re.search(r'Content-Security-Policy "([^"]+)"', caddy)
    preview = re.search(r'"Content-Security-Policy":\s*"([^"]+)"', vite)
    assert prod is not None
    assert preview is not None
    assert prod.group(1) == preview.group(1)
    assert "script-src 'self' 'wasm-unsafe-eval'" in prod.group(1)
    assert "'unsafe-eval'" not in prod.group(1).replace("'wasm-unsafe-eval'", "")
    block = caddy[caddy.index("handle /pyodide/*") :]
    block = block[: block.index("}")]
    assert "immutable" in block
    assert "try_files" not in block


# --- AGR-03, AGR-04 (#203): baholash servislari — worker, beat, sandbox-launcher, sandbox image ---


def test_agr_04_worker_and_beat_run_celery_with_prod_env() -> None:
    worker, beat = SERVICES["worker"], SERVICES["beat"]
    assert worker["image"] == beat["image"] == SERVICES["web"]["image"]
    assert worker["command"][:4] == ["celery", "-A", "config.celery", "worker"]
    assert "--concurrency=2" in worker["command"]
    assert beat["command"][:4] == ["celery", "-A", "config.celery", "beat"]
    for svc in (worker, beat):
        assert svc["environment"]["DJANGO_SETTINGS_MODULE"] == "config.settings.prod"
        assert svc["depends_on"]["migrate"]["condition"] == "service_completed_successfully"
        assert svc["read_only"] is True
        assert svc["restart"] == "unless-stopped"
        assert svc["healthcheck"]
    assert worker["depends_on"]["sandbox-launcher"]["condition"] == "service_healthy"


def test_agr_03_docker_socket_only_in_launcher() -> None:
    mounted = {
        name
        for name, svc in SERVICES.items()
        if any("docker.sock" in str(v) for v in svc.get("volumes", []))
    }
    assert mounted == {"sandbox-launcher"}
    launcher = SERVICES["sandbox-launcher"]
    assert not launcher.get("ports")
    assert launcher["networks"] == ["sandbox"]
    assert launcher["environment"]["SANDBOX_IMAGE"] == SERVICES["sandbox-image"]["image"]
    assert launcher["depends_on"]["sandbox-image"]["condition"] == "service_completed_successfully"
    assert launcher["group_add"] == [
        "${DOCKER_GID:?DOCKER_GID kerak (stat -c %g /var/run/docker.sock)}"
    ]
    assert launcher["read_only"] is True
    assert launcher["healthcheck"]
    assert COMPOSE["x-backend-env"]["SANDBOX_LAUNCHER_URL"] == "http://sandbox-launcher:8080"


def test_agr_03_sandbox_image_is_built_but_not_left_running() -> None:
    image = SERVICES["sandbox-image"]
    assert image["build"]["dockerfile"] == "sandbox/Dockerfile"
    assert image["restart"] == "no"
    assert image["network_mode"] == "none"
    assert SERVICES["sandbox-launcher"]["build"]["dockerfile"] == "sandbox/launcher.Dockerfile"


@pytest.mark.parametrize("name", ["worker", "beat", "sandbox-launcher", "sandbox-image"])
def test_agr_03_grading_containers_drop_capabilities(name: str) -> None:
    assert SERVICES[name]["cap_drop"] == ["ALL"]
    assert "no-new-privileges:true" in SERVICES[name]["security_opt"]


def test_agr_04_whole_budget_including_two_sandboxes_fits_4gb() -> None:
    def mb(value: str) -> int:
        match = re.fullmatch(r"(\d+)([mg])", value)
        assert match, value
        return int(match.group(1)) * (1024 if match.group(2) == "g" else 1)

    always_on = ("db", "redis", "web", "caddy", "worker", "beat", "sandbox-launcher")
    sandboxes = 2 * 512  # launcher: bir vaqtda 2 ta konteyner, har biri --memory 512m (ADR-0007)
    # mem_limit — yuqori chegara (rezerv emas); hammasi birdan to'lganda ham OS ga ≥ 192 MB qoladi.
    assert sum(mb(SERVICES[n]["mem_limit"]) for n in always_on) + sandboxes <= 3904


def test_agr_04_beat_schedules_requeue_stale() -> None:
    from django.conf import settings

    entry: dict[str, Any] = settings.CELERY_BEAT_SCHEDULE["requeue-stale-submissions"]
    assert entry["task"] == "apps.grading.tasks.requeue_stale_submissions"
    assert 30 <= entry["schedule"] <= 300


def test_agr_04_local_demo_compose_grades_too() -> None:
    local = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))["services"]
    assert {"worker", "beat", "sandbox-launcher", "sandbox-image"} <= set(local)
    assert any("docker.sock" in str(v) for v in local["sandbox-launcher"]["volumes"])
    assert not local["sandbox-launcher"].get("ports")
    # #490: lokal demo ham token bilan — worker va launcher'da bir xil, launcher talabiga mos.
    token = local["worker"]["environment"]["SANDBOX_LAUNCHER_TOKEN"]
    assert local["sandbox-launcher"]["environment"]["SANDBOX_LAUNCHER_TOKEN"] == token
    assert len(token) >= 32


def test_agr_04_smoke_checks_worker_and_launcher() -> None:
    text = (ROOT / "deploy" / "smoke.sh").read_text(encoding="utf-8")
    assert "inspect ping" in text
    assert "sandbox-launcher" in text
    assert "/healthz" in text


def test_lab_08_caddy_serves_stlite_immutable_without_spa_fallback() -> None:
    """ADR-0008: `/stlite/<versiya>/` — abadiy kesh, yo'q fayl 404 (SPA sahifasi emas).

    CSP umumiy va o'zgarmagan (yuqoridagi test).
    """
    caddy = (ROOT / "deploy" / "Caddyfile").read_text(encoding="utf-8")
    block = caddy[caddy.index("handle /stlite/*") :]
    block = block[: block.index("}")]
    assert "immutable" in block
    assert "try_files" not in block
    assert caddy.index("handle /stlite/*") < caddy.index("\thandle {")


# --- #542 (ARX-01): prod sozlamalari talab qilgan har o'zgaruvchi compose'dan uzatiladi ---

_INTERPOLATION = re.compile(r"\$\{(?P<name>[A-Z0-9_]+)(?::(?P<op>[?-])(?P<arg>[^}]*))?\}")
# `${VAR:?...}` (server .env dan majburiy) uchun soxta, validatorlardan o'tadigan qiymatlar.
_FAKE_SERVER_ENV = {
    # #557: takrorlangan qism — validatordan o'tadi, gitleaks "generic-api-key" deb ushlamaydi.
    "SECRET_KEY": "q8Z2r7Lw4X" * 6,
    "ALLOWED_HOSTS": "mlab.example.uz",
    "CSRF_TRUSTED_ORIGINS": "https://mlab.example.uz",
    "POSTGRES_PASSWORD": "fake-postgres-password-for-tests",
    "SANDBOX_LAUNCHER_TOKEN": "fake-launcher-token-0123456789abcdef",
    "REDIS_PASSWORD": "fake-redis-password-0123456789abcdef",
    "AI_PROVIDER": "gemini",
    "GEMINI_API_KEY": "fake-gemini-key",
    "ALERT_EMAIL_TO": "owner@example.uz",
    "EMAIL_HOST": "smtp.example.uz",
}


def _compose_env(service: str | None = None) -> dict[str, str]:
    """Servis (default — `x-backend-env`) muhitini `docker compose` kabi to'ldiradi (soxta .env)."""

    def substitute(match: re.Match[str]) -> str:
        name, op, arg = match.group("name"), match.group("op"), match.group("arg")
        if name in _FAKE_SERVER_ENV:
            return _FAKE_SERVER_ENV[name]
        assert op != "?", f"{name}: majburiy, lekin testdagi soxta .env da yo'q"
        return arg or ""

    source = COMPOSE["x-backend-env"] if service is None else SERVICES[service]["environment"]
    return {key: _INTERPOLATION.sub(substitute, str(value)) for key, value in source.items()}


# prod.py bularni talab qilmaydi, aksincha yoqilsa to'xtaydi (ADR-0014) — compose'ga uzatilmaydi.
_FORBIDDEN_IN_PROD = {"MLAB_CONTENT_PUBLIC_ONLY"}


def _env_names_required_by_code() -> set[str]:
    """Koddan: base.py dagi `env.required*`/`env.database` va prod.py tekshiradigan sozlamalar."""
    settings_dir = ROOT / "backend" / "config" / "settings"
    base = (settings_dir / "base.py").read_text(encoding="utf-8")
    prod = (settings_dir / "prod.py").read_text(encoding="utf-8")
    names = set(re.findall(r"env\.(?:required(?:_list)?|database)\(\s*\"([A-Z0-9_]+)\"", base))
    imported = re.search(r"from config\.settings\.base import \(([^)]*)\)", prod)
    assert imported, "prod.py: base'dan tekshiriladigan sozlamalar importi topilmadi"
    names |= {n.strip() for n in imported.group(1).split(",") if n.strip()}
    names -= _FORBIDDEN_IN_PROD
    if "AI_PROVIDER" in names:  # gemini kalitsiz ishga tushmaydi (base.py, fail fast)
        names.add("GEMINI_API_KEY")
    return names


def test_nfr_08_compose_passes_all_required_env() -> None:
    required = _env_names_required_by_code()
    assert {"SECRET_KEY", "DATABASE_URL", "AI_PROVIDER", "GEMINI_API_KEY"} <= required
    # #544: launcher tokeni faqat worker'ga (prod.py uni faqat MLAB_PROCESS=worker da talab qiladi).
    missing = required - set(COMPOSE["x-backend-env"]) - {"SANDBOX_LAUNCHER_TOKEN"}
    assert not missing, f"x-backend-env da yo'q: {sorted(missing)}"
    assert required - set(SERVICES["worker"]["environment"]) == set()
    for service in SERVICES.values():
        assert not _FORBIDDEN_IN_PROD & set(service.get("environment", {}))


def test_nfr_17_alert_email_settings_are_passed_and_mandatory() -> None:
    # #551: web (5xx hisoblagichi) va beat/worker (email) bir xil sozlamalarni oladi.
    backend_env = COMPOSE["x-backend-env"]
    for var in ("ALERT_EMAIL_TO", "EMAIL_HOST"):
        assert str(backend_env[var]).startswith(f"${{{var}:?"), f"{var} majburiy emas"
    for var in (
        "EMAIL_PORT",
        "EMAIL_HOST_USER",
        "EMAIL_HOST_PASSWORD",
        "EMAIL_USE_TLS",
        "DEFAULT_FROM_EMAIL",
        "ALERT_5XX_THRESHOLD",
        "ALERT_QUEUE_DEPTH",
        "ALERT_QUEUE_WAIT_SECONDS",
        "ALERT_DISK_FREE_PERCENT",
        "ALERT_REPEAT_MINUTES",
    ):
        assert var in backend_env, var
    assert "EMAIL" not in str(SERVICES["sandbox-launcher"].get("environment", {}))


def test_nfr_08_ai_secrets_are_mandatory_in_compose() -> None:
    backend_env = COMPOSE["x-backend-env"]
    for var in ("AI_PROVIDER", "GEMINI_API_KEY"):
        assert str(backend_env[var]).startswith(f"${{{var}:?"), f"{var} majburiy emas"


def _django_setup(env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    base = {key: os.environ[key] for key in ("PATH", "HOME") if key in os.environ}
    return subprocess.run(
        [sys.executable, "-c", "import django; django.setup()"],
        cwd=ROOT / "backend",
        env=base | env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


@pytest.mark.parametrize("service", [None, "worker"])
def test_nfr_08_prod_settings_load_with_compose_env(service: str | None) -> None:
    """Birinchi deploy'da `migrate` yiqilmasin: compose env bilan prod sozlamalari yuklanadi.

    `None` — web, beat, migrate (umumiy `x-backend-env`, #544 dan launcher tokenisiz);
    `worker` — token bilan.
    """
    env = _compose_env(service)
    assert env["AI_PROVIDER"] == "gemini"
    assert ("SANDBOX_LAUNCHER_TOKEN" in env) is (service == "worker")
    result = _django_setup(env)
    assert result.returncode == 0, result.stderr[-2000:]


def test_nfr_06_661_uvicorn_keepalive_outlives_caddy_upstream_idle() -> None:
    # #661: uvicorn bo'sh ulanishni Caddy'dan (upstream keep-alive default 2 daqiqa) oldin yopsa,
    # Caddy yopilayotgan ulanishga so'rov yuboradi → tasodifiy 502 (yuklama sinovida 0,06% uzilish).
    cmd_line = next(
        ln
        for ln in (ROOT / "backend" / "Dockerfile").read_text(encoding="utf-8").splitlines()
        if ln.startswith("CMD ")
    )
    cmd = json.loads(cmd_line.removeprefix("CMD "))
    assert cmd[0] == "uvicorn"
    assert "--timeout-keep-alive" in cmd
    assert int(cmd[cmd.index("--timeout-keep-alive") + 1]) > 120


def test_agr_03_544_worker_without_launcher_token_fails_fast() -> None:
    env = _compose_env("worker")
    del env["SANDBOX_LAUNCHER_TOKEN"]
    result = _django_setup(env)
    assert result.returncode != 0
    assert "SANDBOX_LAUNCHER_TOKEN" in result.stderr


# --- #550 (S-08, #540 F4): Django admin faqat ishonchli tarmoqdan; CSP'da blob: rasm ---


def test_nfr_08_550_admin_limited_by_remote_ip() -> None:
    import re

    caddy = (ROOT / "deploy" / "Caddyfile").read_text(encoding="utf-8")
    block = caddy[caddy.index("@admin_blocked {") :]
    block = block[: block.index("\n\t}")]
    assert re.search(r"^\s*path /admin /admin/\*\s*$", block, re.MULTILINE)
    assert "not remote_ip {$ADMIN_ALLOWED_CIDRS:private_ranges}" in block
    # Caddy `respond` direktivasini `handle` dan keyin bajaradi — shuning uchun `handle` bloki va u
    # `@backend` dan oldin (bir xil direktivali nomli matcher'lar fayl tartibida tekshiriladi).
    blocked = caddy[caddy.index("handle @admin_blocked {") :]
    assert blocked[: blocked.index("}")].split("{", 1)[1].strip() == "respond 403"
    assert caddy.index("handle @admin_blocked {") < caddy.index("handle @backend")
    compose = (ROOT / "deploy" / "compose.prod.yaml").read_text(encoding="utf-8")
    assert "ADMIN_ALLOWED_CIDRS: ${ADMIN_ALLOWED_CIDRS:-private_ranges}" in compose
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "ADMIN_ALLOWED_CIDRS=" in example


def test_nfr_08_550_csp_allows_blob_images_in_prod_and_preview() -> None:
    import re

    caddy = (ROOT / "deploy" / "Caddyfile").read_text(encoding="utf-8")
    vite = (ROOT / "frontend" / "vite.config.ts").read_text(encoding="utf-8")
    for text in (caddy, vite):
        csp = re.search(r'Content-Security-Policy"?:?\s*"([^"]+)"', text)
        assert csp is not None
        assert "img-src 'self' data: blob:;" in csp.group(1)
