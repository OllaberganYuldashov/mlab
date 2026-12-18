"""Lokal ishlab chiqish. Qiymatlar .env.example asosida (soxta)."""

from config import env
from config.settings.base import *  # noqa: F403

DEBUG = env.boolean("DEBUG", default=False)

# #551: SMTP sozlanmagan bo'lsa email (masalan `send_test_alert`) konsolga chiqadi.
from config.settings.base import EMAIL_HOST  # noqa: E402

EMAIL_BACKEND = (
    "django.core.mail.backends.smtp.EmailBackend"
    if EMAIL_HOST
    else "django.core.mail.backends.console.EmailBackend"
)
