"""Prod sozlamalari: universitet serveri, Caddy ortida (HTTPS Caddy'da tugaydi)."""

import re

from django.core.exceptions import ImproperlyConfigured

from config import env
from config.settings.base import *  # noqa: F403
from config.settings.base import (
    AI_PROVIDER,
    ALERT_EMAIL_TO,
    ALLOWED_HOSTS,
    EMAIL_HOST,
    SANDBOX_BACKEND,
    SANDBOX_LAUNCHER_TOKEN,
    SANDBOX_LAUNCHER_URL,
    SECRET_KEY,
)

env.validate_production(
    secret_key=SECRET_KEY,
    allowed_hosts=ALLOWED_HOSTS,
    trusted_proxy_count=env.optional_int("TRUSTED_PROXY_COUNT", 0),
)

if SANDBOX_BACKEND == "fake":  # soxta sandbox baho qo'ymasin (AGR-03)
    raise ImproperlyConfigured("SANDBOX_BACKEND=fake prod'da taqiqlangan")
# #435: launcher manzili yo'q bo'lsa birinchi baholashda emas, start'da to'xtaymiz (fail fast).
if not re.fullmatch(r"https?://[^\s/]+(:[0-9]+)?/?", SANDBOX_LAUNCHER_URL.strip()):
    raise ImproperlyConfigured(
        "SANDBOX_LAUNCHER_URL prod'da majburiy: http://<host>:<port> (masalan http://sandbox-launcher:8080)"
    )
# #490: launcher tokensiz `/run`ni rad etadi — har baholash 401 bo'lmasin, start'da to'xtaymiz.
# Uzunlik va belgilar launcher'dagi `check_token` bilan bir xil (32+ ASCII, bo'shliqsiz).
if not re.fullmatch(r"[!-~]{32,}", SANDBOX_LAUNCHER_TOKEN):
    raise ImproperlyConfigured(
        "SANDBOX_LAUNCHER_TOKEN prod'da majburiy: kamida 32 belgi "
        "(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
    )
if AI_PROVIDER == "fake":  # talabaga soxta AI javobi ketmasin (AI-07)
    raise ImproperlyConfigured("AI_PROVIDER=fake prod'da taqiqlangan")
# #551 (NFR-17): xato va osilgan navbat haqida egasi talabalardan emas, email'dan bilsin.
if not ALERT_EMAIL_TO:
    raise ImproperlyConfigured("ALERT_EMAIL_TO prod'da majburiy (docs/learn/alerting.md)")
if not EMAIL_HOST:
    raise ImproperlyConfigured("EMAIL_HOST prod'da majburiy: SMTP server (docs/learn/alerting.md)")

DEBUG = False
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = env.boolean("SECURE_SSL_REDIRECT", default=True)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31_536_000
SECURE_HSTS_PRELOAD = False
