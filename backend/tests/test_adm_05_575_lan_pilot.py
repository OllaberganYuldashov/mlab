"""ADM-05, NFR-02, NFR-08 (#575): LAN pilot profili — HTTP (domensiz), yopiq tarmoq, prod himoyasi.

`config.settings.lan` prod'dan meros oladi va faqat HTTPS'ga bog'liq uchta narsani o'chiradi
(SSL yo'naltirish, `Secure` cookie, HSTS). `deploy/compose.lan.yaml` — `compose.prod.yaml` ustiga
qo'yiladigan override: faqat settings moduli va Caddy porti (80) o'zgaradi.
"""

from __future__ import annotations

import os
import secrets
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
import yaml
from django.test import Client
from django.utils import timezone

from tests.test_adm_04_backup_deploy_scripts import run, sandbox, set_env_file
from tests.test_nfr_16_settings_fail_fast import BACKEND_DIR, DEV_ENV, run_django

__all__ = ["sandbox"]  # pytest fixture (import qilingan)

ROOT = BACKEND_DIR.parent
DEPLOY = ROOT / "deploy"

LAN_ENV = {
    **DEV_ENV,
    "SECRET_KEY": secrets.token_urlsafe(48),
    "ALLOWED_HOSTS": "192.168.1.10",
    "TRUSTED_PROXY_COUNT": "1",
    "AI_PROVIDER": "gemini",
    "GEMINI_API_KEY": secrets.token_urlsafe(24),
    "SANDBOX_LAUNCHER_URL": "http://sandbox-launcher:8080",
    "ALERT_EMAIL_TO": "owner@example.uz",
    "EMAIL_HOST": "smtp.example.uz",
}

LAN_PROBE = (
    "import django; django.setup(); from django.conf import settings as s; "
    "print(s.DEBUG, s.SECURE_SSL_REDIRECT, s.SESSION_COOKIE_SECURE, s.CSRF_COOKIE_SECURE, "
    "s.SECURE_HSTS_SECONDS, s.SESSION_COOKIE_HTTPONLY)"
)

# HTTPS yo'q — shu to'rttasi kutiladi va boshqasi bo'lmasligi kerak (docs/learn/lan-pilot.md).
EXPECTED_DEPLOY_WARNINGS = {"security.W004", "security.W008", "security.W012", "security.W016"}


class _ComposeLoader(yaml.SafeLoader):
    """`!override`/`!reset` (Compose merge teglari) — qiymatni o'zini qaytaradi."""


def _tagged(loader: yaml.SafeLoader, node: yaml.Node) -> Any:
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    if isinstance(node, yaml.MappingNode):
        return loader.construct_mapping(node)
    return loader.construct_scalar(node)  # type: ignore[arg-type]


_ComposeLoader.add_constructor("!override", _tagged)
_ComposeLoader.add_constructor("!reset", _tagged)

LAN_TEXT = (DEPLOY / "compose.lan.yaml").read_text(encoding="utf-8")
LAN: dict[str, Any] = yaml.load(LAN_TEXT, Loader=_ComposeLoader)  # noqa: S506 — SafeLoader'dan meros
PROD: dict[str, Any] = yaml.safe_load((DEPLOY / "compose.prod.yaml").read_text(encoding="utf-8"))
BACKEND_SERVICES = ("migrate", "web", "worker", "beat")


def run_lan(env: dict[str, str], probe: str = LAN_PROBE) -> subprocess.CompletedProcess[str]:
    clean_env = {
        "PATH": os.environ.get("PATH", ""),
        "DJANGO_SETTINGS_MODULE": "config.settings.lan",
    }
    clean_env.update(env)
    return subprocess.run(
        [sys.executable, "-c", probe],
        cwd=BACKEND_DIR,
        env=clean_env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


# --- config.settings.lan ---


def test_adm_05_575_lan_settings_disable_only_https_parts() -> None:
    result = run_lan(LAN_ENV)
    assert result.returncode == 0, result.stderr
    # DEBUG o'chiq; SSL yo'naltirish, Secure cookie va HSTS — yo'q; HttpOnly qoladi.
    assert result.stdout.split() == ["False", "False", "False", "False", "0", "True"]


def test_adm_05_575_lan_ignores_ssl_redirect_env() -> None:
    # compose'dagi SECURE_SSL_REDIRECT=true (default) LAN'ni HTTPS'ga yo'naltirib qo'ymasin.
    result = run_lan({**LAN_ENV, "SECURE_SSL_REDIRECT": "true"})
    assert result.returncode == 0, result.stderr
    assert result.stdout.split()[1] == "False"


@pytest.mark.parametrize(
    ("override", "message"),
    [
        ({"SECRET_KEY": "dev-only-change-me"}, "SECRET_KEY"),
        ({"ALLOWED_HOSTS": "*"}, "ALLOWED_HOSTS"),
        ({"AI_PROVIDER": "fake"}, "AI_PROVIDER"),
        ({"SANDBOX_BACKEND": "fake"}, "SANDBOX_BACKEND"),
        ({"ALERT_EMAIL_TO": ""}, "ALERT_EMAIL_TO"),
        ({"SANDBOX_LAUNCHER_URL": ""}, "SANDBOX_LAUNCHER_URL"),
    ],
)
def test_adm_05_575_lan_keeps_prod_fail_fast(override: dict[str, str], message: str) -> None:
    result = run_lan({**LAN_ENV, **override})
    assert result.returncode != 0
    assert message in result.stderr


def test_adm_05_575_lan_worker_still_requires_launcher_token() -> None:
    result = run_lan({**LAN_ENV, "MLAB_PROCESS": "worker"})
    assert result.returncode != 0
    assert "SANDBOX_LAUNCHER_TOKEN" in result.stderr


def test_adm_05_575_check_deploy_reports_only_expected_warnings() -> None:
    clean_env = {"PATH": os.environ.get("PATH", ""), **LAN_ENV}
    result = subprocess.run(
        [sys.executable, "manage.py", "check", "--deploy", "--settings=config.settings.lan"],
        cwd=BACKEND_DIR,
        env=clean_env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    output = result.stdout + result.stderr
    assert set(_codes(output)) == EXPECTED_DEPLOY_WARNINGS, output


def _codes(output: str) -> list[str]:
    return [part.strip("()") for part in output.split() if part.startswith("(security.")]


def test_adm_05_575_prod_settings_unchanged() -> None:
    # LAN profili prod'ga ta'sir qilmaydi: prod'da cookie'lar hali ham faqat HTTPS orqali.
    result = run_django("config.settings.prod", LAN_ENV)
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ["False", "True", "True"]


# --- deploy/compose.lan.yaml ---


def test_adm_05_575_lan_override_uses_lan_settings_for_every_backend_service() -> None:
    for name in BACKEND_SERVICES:
        env = LAN["services"][name]["environment"]
        assert env["DJANGO_SETTINGS_MODULE"] == "config.settings.lan", name
        assert env["SECURE_SSL_REDIRECT"] == "false", name


def test_adm_05_575_lan_override_publishes_only_http_port() -> None:
    caddy = LAN["services"]["caddy"]
    assert "!override" in LAN_TEXT  # ro'yxat birlashtirilmaydi — 443 olib tashlanadi
    assert caddy["ports"] == ["80:80"]
    assert caddy["environment"]["SITE_ADDRESS"] == ":80"
    published = {name for name, svc in LAN["services"].items() if svc.get("ports")}
    assert published == {"caddy"}


# Override faqat shu kalitlarni o'zgartiradi; read_only, cap_drop, tarmoqlar, mem_limit — prod'dan.
ALLOWED_OVERRIDE_KEYS = {"environment", "ports"}


@pytest.mark.parametrize("name", sorted(LAN["services"]))
def test_adm_05_575_lan_override_keeps_prod_hardening(name: str) -> None:
    assert name in PROD["services"], f"{name}: prod'da yo'q servis"
    assert set(LAN["services"][name]) <= ALLOWED_OVERRIDE_KEYS, name


def test_adm_05_575_lan_override_adds_no_networks_or_volumes() -> None:
    assert {key for key in LAN if not key.startswith("x-")} == {"services"}


def test_adm_05_575_lan_env_example_has_only_fake_values() -> None:
    text = (DEPLOY / "lan.env.example").read_text(encoding="utf-8")
    assert "MLAB_PROFILE=lan" in text
    assert "SITE_ADDRESS=:80" in text
    assert "CSRF_TRUSTED_ORIGINS=http://" in text
    for line in text.splitlines():
        if "PASSWORD=" in line or "SECRET_KEY=" in line or "TOKEN=" in line:
            value = line.split("=", 1)[1]
            assert value == "" or value.startswith("change-me"), line


# --- skriptlar: MLAB_PROFILE=lan ---


def test_adm_05_575_scripts_add_lan_override_when_profile_is_lan(sandbox: dict[str, str]) -> None:
    set_env_file(sandbox, "SITE_ADDRESS=:80\nPOSTGRES_PASSWORD=x\nMLAB_PROFILE=lan\n")
    result = run("smoke.sh", env=sandbox)
    assert result.returncode == 0, result.stderr
    log = Path(sandbox["FAKE_LOG"]).read_text()
    assert "compose.lan.yaml" in log
    assert "http://127.0.0.1/readyz" in log
    assert "http://127.0.0.1/login" in log  # login sahifasi (SPA) ham ochiladi


def test_adm_05_575_scripts_use_prod_only_without_profile(sandbox: dict[str, str]) -> None:
    result = run("smoke.sh", env=sandbox)
    assert result.returncode == 0, result.stderr
    log = Path(sandbox["FAKE_LOG"]).read_text()
    assert "compose.lan.yaml" not in log
    assert "https://mlab.example.uz/login" in log


def test_adm_05_575_unknown_profile_rejected(sandbox: dict[str, str]) -> None:
    set_env_file(sandbox, "SITE_ADDRESS=:80\nPOSTGRES_PASSWORD=x\nMLAB_PROFILE=lab\n")
    result = run("smoke.sh", env=sandbox)
    assert result.returncode != 0
    assert "MLAB_PROFILE" in result.stderr


# --- soat (ADM-03): /readyz server vaqtini ko'rsatadi ---


@pytest.mark.django_db
def test_adm_05_575_readyz_reports_server_time(client: Client) -> None:
    body = client.get("/readyz").json()
    assert body["server_time"].endswith("Z") or "+" in body["server_time"]
    shown = datetime.fromisoformat(body["server_time"].replace("Z", "+00:00"))
    assert abs((timezone.now() - shown).total_seconds()) < 5


def test_adm_05_575_lan_pilot_guide_covers_required_topics() -> None:
    text = (ROOT / "docs" / "learn" / "lan-pilot.md").read_text(encoding="utf-8")
    for topic in (
        "WSL2",
        "w32tm /resync",
        "compose.lan.yaml",
        "deploy/lan.env.example",
        "firewall",
        "Pyodide",
        "backup.sh",
        "SET-02",
        "smoke.sh",
        "check --deploy --settings=config.settings.lan",
    ):
        assert topic in text, topic
