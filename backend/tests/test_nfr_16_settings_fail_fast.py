"""NFR-16/R0-01: majburiy sozlama yo'q bo'lsa ilova ishga tushmaydi (fail fast).

Har holat alohida Python jarayonida tekshiriladi: sozlamalar modul import qilinganda o'qiladi,
shuning uchun haqiqiy ishga tushishni faqat yangi jarayon to'g'ri ko'rsatadi.
"""

from __future__ import annotations

import os
import secrets
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]

DEV_ENV = {
    "SECRET_KEY": "dev-only-change-me",
    "DATABASE_URL": "postgres://mlab:mlab@localhost:5432/mlab",
    "REDIS_URL": "redis://localhost:6379/0",
    "ALLOWED_HOSTS": "localhost,127.0.0.1",
}
# Har ishga tushishda yangi tasodifiy kalit: repoda kalitga o'xshash literal saqlanmaydi.
STRONG_KEY = secrets.token_urlsafe(48)

PROBE = (
    "import django; django.setup(); from django.conf import settings; "
    "print(settings.DEBUG, settings.SESSION_COOKIE_SECURE, settings.CSRF_COOKIE_SECURE)"
)


def run_django(settings_module: str, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    clean_env = {"PATH": os.environ.get("PATH", ""), "DJANGO_SETTINGS_MODULE": settings_module}
    if sys.platform == "win32" and "SYSTEMROOT" in os.environ:
        clean_env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    clean_env.update(env)
    return subprocess.run(
        [sys.executable, "-c", PROBE],
        cwd=BACKEND_DIR,
        env=clean_env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


@pytest.mark.parametrize("missing", sorted(DEV_ENV))
def test_nfr_16_app_refuses_to_start_without_required_setting(missing: str) -> None:
    env = {k: v for k, v in DEV_ENV.items() if k != missing}
    result = run_django("config.settings.dev", env)
    assert result.returncode != 0
    assert "ImproperlyConfigured" in result.stderr
    assert missing in result.stderr


@pytest.mark.parametrize("missing", sorted(DEV_ENV))
def test_nfr_16_blank_value_counts_as_missing(missing: str) -> None:
    env = {**DEV_ENV, missing: "   "}
    result = run_django("config.settings.dev", env)
    assert result.returncode != 0
    assert missing in result.stderr


def test_nfr_16_dev_starts_with_all_required_settings() -> None:
    result = run_django("config.settings.dev", DEV_ENV)
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ["False", "False", "False"]


def test_nfr_16_dev_debug_is_read_from_env() -> None:
    result = run_django("config.settings.dev", {**DEV_ENV, "DEBUG": "true"})
    assert result.returncode == 0, result.stderr
    assert result.stdout.split()[0] == "True"


def test_nfr_16_invalid_boolean_is_rejected() -> None:
    result = run_django("config.settings.dev", {**DEV_ENV, "DEBUG": "ha"})
    assert result.returncode != 0
    assert "DEBUG" in result.stderr


def test_nfr_16_prod_rejects_dev_secret_key() -> None:
    result = run_django("config.settings.prod", DEV_ENV)
    assert result.returncode != 0
    assert "SECRET_KEY" in result.stderr


def test_nfr_16_prod_rejects_wildcard_host() -> None:
    env = {**DEV_ENV, "SECRET_KEY": STRONG_KEY, "ALLOWED_HOSTS": "*"}
    result = run_django("config.settings.prod", env)
    assert result.returncode != 0
    assert "ALLOWED_HOSTS" in result.stderr


def test_nfr_16_prod_starts_secure_with_valid_settings() -> None:
    env = {
        **DEV_ENV,
        "SECRET_KEY": STRONG_KEY,
        "ALLOWED_HOSTS": "mlab.example.uz",
        "TRUSTED_PROXY_COUNT": "1",
        "AI_PROVIDER": "gemini",
        "GEMINI_API_KEY": secrets.token_urlsafe(24),
        "SANDBOX_LAUNCHER_URL": "http://sandbox-launcher:8080",
        "SANDBOX_LAUNCHER_TOKEN": secrets.token_urlsafe(32),
        "ALERT_EMAIL_TO": "owner@example.uz",
        "EMAIL_HOST": "smtp.example.uz",
    }
    result = run_django("config.settings.prod", env)
    assert result.returncode == 0, result.stderr
    # DEBUG o'chiq, cookie'lar faqat HTTPS orqali
    assert result.stdout.split() == ["False", "True", "True"]


def test_agr_05_prod_rejects_public_only_content() -> None:
    """ADR-0014: yashirin testsiz baholash va to'ldiruvchi javoblar prod'ga chiqmasin."""
    env = {
        **DEV_ENV,
        "SECRET_KEY": STRONG_KEY,
        "ALLOWED_HOSTS": "mlab.example.uz",
        "TRUSTED_PROXY_COUNT": "1",
        "MLAB_CONTENT_PUBLIC_ONLY": "1",
    }
    result = run_django("config.settings.prod", env)
    assert result.returncode != 0
    assert "ImproperlyConfigured" in result.stderr
    assert "MLAB_CONTENT_PUBLIC_ONLY" in result.stderr


def test_agr_05_dev_accepts_public_only_content() -> None:
    result = run_django("config.settings.dev", {**DEV_ENV, "MLAB_CONTENT_PUBLIC_ONLY": "1"})
    assert result.returncode == 0, result.stderr


def test_nfr_16_prod_requires_trusted_proxy_count() -> None:
    env = {**DEV_ENV, "SECRET_KEY": STRONG_KEY, "ALLOWED_HOSTS": "mlab.example.uz"}
    result = run_django("config.settings.prod", env)
    assert result.returncode != 0
    assert "TRUSTED_PROXY_COUNT" in result.stderr


PROD_ENV = {
    **DEV_ENV,
    "SECRET_KEY": STRONG_KEY,
    "ALLOWED_HOSTS": "mlab.example.uz",
    "TRUSTED_PROXY_COUNT": "1",
    "SANDBOX_LAUNCHER_URL": "http://sandbox-launcher:8080",
    "SANDBOX_LAUNCHER_TOKEN": secrets.token_urlsafe(32),
    "ALERT_EMAIL_TO": "owner@example.uz",
    "EMAIL_HOST": "smtp.example.uz",
}


@pytest.mark.parametrize("url", ["", "   ", "sandbox-launcher:8080", "ftp://sandbox-launcher"])
def test_nfr_16_prod_requires_sandbox_launcher_url(url: str) -> None:
    # #435: launcher manzili yo'q bo'lsa prod start'da to'xtaydi (birinchi baholashda emas).
    env = {**PROD_ENV, "AI_PROVIDER": "gemini", "GEMINI_API_KEY": secrets.token_urlsafe(24)}
    result = run_django("config.settings.prod", {**env, "SANDBOX_LAUNCHER_URL": url})
    assert result.returncode != 0
    assert "SANDBOX_LAUNCHER_URL" in result.stderr


@pytest.mark.parametrize("token", ["", "   ", "x" * 31, "x" * 20 + " " + "x" * 20])
def test_agr_03_490_prod_worker_requires_strong_launcher_token(token: str) -> None:
    # #490: launcher tokensiz `/run`ni rad etadi — worker start'da to'xtaydi (har baholash 401 emas)
    env = {**PROD_ENV, "AI_PROVIDER": "gemini", "GEMINI_API_KEY": secrets.token_urlsafe(24)}
    result = run_django(
        "config.settings.prod", {**env, "MLAB_PROCESS": "worker", "SANDBOX_LAUNCHER_TOKEN": token}
    )
    assert result.returncode != 0
    assert "SANDBOX_LAUNCHER_TOKEN" in result.stderr


@pytest.mark.parametrize("token", ["x" * 31, "x" * 20 + " " + "x" * 20])
def test_agr_03_544_prod_rejects_weak_launcher_token_in_any_process(token: str) -> None:
    # Berilgan bo'lsa — har jarayonda kuchli bo'lsin (xato sozlama jim o'tib ketmasin).
    env = {**PROD_ENV, "AI_PROVIDER": "gemini", "GEMINI_API_KEY": secrets.token_urlsafe(24)}
    result = run_django("config.settings.prod", {**env, "SANDBOX_LAUNCHER_TOKEN": token})
    assert result.returncode != 0
    assert "SANDBOX_LAUNCHER_TOKEN" in result.stderr


@pytest.mark.parametrize(
    ("process", "token"), [("", ""), ("web", "   "), ("beat", ""), ("migrate", "")]
)
def test_agr_03_544_prod_web_starts_without_launcher_token(process: str, token: str) -> None:
    # #544 (S-04): token faqat worker'da — web, beat, migrate uni olmaydi va tokensiz ishga tushadi.
    env = {**PROD_ENV, "AI_PROVIDER": "gemini", "GEMINI_API_KEY": secrets.token_urlsafe(24)}
    env = {**env, "SANDBOX_LAUNCHER_TOKEN": token, "MLAB_PROCESS": process}
    result = run_django("config.settings.prod", env)
    assert result.returncode == 0, result.stderr


def test_agr_03_544_prod_rejects_unknown_process() -> None:
    env = {**PROD_ENV, "AI_PROVIDER": "gemini", "GEMINI_API_KEY": secrets.token_urlsafe(24)}
    result = run_django("config.settings.prod", {**env, "MLAB_PROCESS": "wroker"})
    assert result.returncode != 0
    assert "MLAB_PROCESS" in result.stderr


def test_nfr_16_db_connections_are_health_checked() -> None:
    # #435: uzilgan ulanish qayta ishlatilmasin. #543 dan Django buni psycopg pool'ga
    # `check_connection` qilib uzatadi; CONN_MAX_AGE=0 — pool talabi (test_nfr_01_db_pool.py).
    from django.conf import settings

    assert settings.DATABASES["default"]["OPTIONS"]["pool"]
    assert settings.DATABASES["default"]["CONN_HEALTH_CHECKS"] is True


def test_nfr_16_asgi_application_defined_once() -> None:
    base = (BACKEND_DIR / "config/settings/base.py").read_text(encoding="utf-8")
    assert base.count("\nASGI_APPLICATION =") == 1


def test_nfr_16_celery_settings_module_policy_matches_manage_and_prod_compose() -> None:
    # #435: celery default'i manage.py bilan bir xil (dev); prod'da compose uni aniq beradi.
    import yaml

    default = 'os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")'
    assert default in (BACKEND_DIR / "manage.py").read_text(encoding="utf-8")
    assert default in (BACKEND_DIR / "config/celery.py").read_text(encoding="utf-8")
    compose = yaml.safe_load(
        (BACKEND_DIR.parent / "deploy/compose.prod.yaml").read_text(encoding="utf-8")
    )
    for name in ("worker", "beat"):
        env = compose["services"][name]["environment"]
        assert env["DJANGO_SETTINGS_MODULE"] == "config.settings.prod", name


def test_ai_07_prod_rejects_fake_ai_provider() -> None:
    # #228: talabaga soxta AI javobi ketmasin — prod'da faqat haqiqiy provayder.
    result = run_django("config.settings.prod", {**PROD_ENV, "AI_PROVIDER": "fake"})
    assert result.returncode != 0
    assert "AI_PROVIDER" in result.stderr


@pytest.mark.parametrize("key", ["", "   "])
def test_ai_07_gemini_without_key_fails_fast(key: str) -> None:
    for module, env in (("config.settings.dev", DEV_ENV), ("config.settings.prod", PROD_ENV)):
        result = run_django(module, {**env, "AI_PROVIDER": "gemini", "GEMINI_API_KEY": key})
        assert result.returncode != 0
        assert "GEMINI_API_KEY" in result.stderr


def test_ai_07_unknown_ai_provider_rejected() -> None:
    result = run_django("config.settings.dev", {**DEV_ENV, "AI_PROVIDER": "openai"})
    assert result.returncode != 0
    assert "AI_PROVIDER" in result.stderr


@pytest.mark.parametrize("var", ["AUTH_LOGIN_RATE", "AUTH_LOGIN_GLOBAL_RATE"])
@pytest.mark.parametrize("bad_value", ["120/min", "120/s", "0/minute", "-5/minute", "bad"])
def test_nfr_16_invalid_login_rate_fails_fast(var: str, bad_value: str) -> None:
    """#421: lockout._PERIODS ga mos kelmaydigan login rate startda rad etiladi."""
    result = run_django("config.settings.dev", {**DEV_ENV, var: bad_value})
    assert result.returncode != 0
    assert "ImproperlyConfigured" in result.stderr
    assert var in result.stderr


def test_nfr_16_valid_login_rates_accepted() -> None:
    result = run_django(
        "config.settings.dev",
        {**DEV_ENV, "AUTH_LOGIN_RATE": "10/second", "AUTH_LOGIN_GLOBAL_RATE": "1000/hour"},
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(
    ("override", "name"),
    [
        ({"ALERT_EMAIL_TO": ""}, "ALERT_EMAIL_TO"),
        ({"ALERT_EMAIL_TO": "not-an-email"}, "ALERT_EMAIL_TO"),
        ({"ALERT_EMAIL_TO": "a@example.uz,b@"}, "ALERT_EMAIL_TO"),
        ({"EMAIL_HOST": ""}, "EMAIL_HOST"),
        ({"EMAIL_PORT": "smtp"}, "EMAIL_PORT"),
        ({"EMAIL_USE_TLS": "maybe"}, "EMAIL_USE_TLS"),
        ({"ALERT_5XX_THRESHOLD": "0"}, "ALERT_5XX_THRESHOLD"),
    ],
)
def test_nfr_17_prod_requires_alert_email_and_smtp(override: dict[str, str], name: str) -> None:
    # #551: ogohlantirish email'isiz prod ishga tushmaydi — muammo haqida egasi bilmay qolmasin.
    env = {**PROD_ENV, "AI_PROVIDER": "gemini", "GEMINI_API_KEY": secrets.token_urlsafe(24)}
    result = run_django("config.settings.prod", {**env, **override})
    assert result.returncode != 0
    assert name in result.stderr


def test_nfr_17_dev_starts_without_email_settings() -> None:
    result = run_django("config.settings.dev", DEV_ENV)
    assert result.returncode == 0, result.stderr
