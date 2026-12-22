"""Umumiy sozlamalar. Muhitga xos fayllar: dev.py, test.py, prod.py.

Hamma muhitga bog'liq qiymat muhit o'zgaruvchisidan o'qiladi (config/env.py); majburiysi
yo'q bo'lsa ilova ishga tushmaydi. Yangi sozlama: .env.example (soxta qiymat) va
docs/SECURITY.md jadvaliga qo'shiladi.
"""

from __future__ import annotations

import re
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from config import env

BASE_DIR = Path(__file__).resolve().parents[2]

# --- Majburiy sozlamalar (fail fast) ---
SECRET_KEY = env.required("SECRET_KEY")
ALLOWED_HOSTS = env.required_list("ALLOWED_HOSTS")
# #543 (ARX-02, ADR-0010): ASGI ostida `CONN_MAX_AGE>0` thread'ga bog'langan ulanishlarni
# oqizardi (3x yuklamada `too many clients`). Endi har jarayonda psycopg pool: `CONN_MAX_AGE=0`
# (pool talabi), ulanishlar soni `DB_POOL_MAX_SIZE` dan oshmaydi. CONN_HEALTH_CHECKS — pool
# ulanishni berishdan oldin tekshiradi (DB restart — 500 emas; #435). Byudjet — ADR-0010.
DB_POOL_MIN_SIZE = env.optional_int("DB_POOL_MIN_SIZE", 1)
DB_POOL_MAX_SIZE = env.optional_int("DB_POOL_MAX_SIZE", 10)
if not 1 <= DB_POOL_MIN_SIZE <= DB_POOL_MAX_SIZE:
    raise ImproperlyConfigured(
        "DB_POOL_MIN_SIZE: 1 ≤ DB_POOL_MIN_SIZE ≤ DB_POOL_MAX_SIZE bo'lishi kerak"
    )
DATABASES = {
    "default": {
        **env.database("DATABASE_URL"),
        "CONN_MAX_AGE": 0,
        "OPTIONS": {
            "pool": {
                "min_size": DB_POOL_MIN_SIZE,
                "max_size": DB_POOL_MAX_SIZE,
                "timeout": 10,  # bo'sh ulanish 10 s da topilmasa — xato, cheksiz navbat emas
            },
        },
        # Django buni pool'ga `check=ConnectionPool.check_connection` qilib uzatadi.
        "CONN_HEALTH_CHECKS": True,
    }
}
REDIS_URL = env.required("REDIS_URL")

CSRF_TRUSTED_ORIGINS = env.optional_list("CSRF_TRUSTED_ORIGINS")
DEBUG = False

# django.contrib.admin AUTH_USER_MODEL'ga bog'liq migratsiyaga ega, shuning uchun custom User
# (R0-04, accounts.0001) birinchi migratsiya bo'ldi. Admin ilovasi R0-12 da yoqildi (audit — faqat
# o'qish); admin URL'i va rollar bo'yicha kirish R0-05 da ulanadi.
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "apps.accounts",
    "apps.audit",
    "apps.courses",
    "apps.sections",
    "apps.labs",
    "apps.grading",
    "apps.monitoring",
    "apps.chat",
    "apps.tutor",
    "apps.reports",
    "apps.certificates",
    "apps.gamification",
]

# ACC-05 (I1-11): WebSocket — Django Channels, kanal qatlami Redis'da (ADR-0001).
ASGI_APPLICATION = "config.asgi.application"
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {"hosts": [REDIS_URL], "prefix": "mlab:ws"},
    }
}

# AUTH-01: login — Hemis ID (R0-04). Loyihaning birinchi migratsiyasi shu modelda.
AUTH_USER_MODEL = "accounts.User"

MIDDLEWARE = [
    # Birinchi: keyingi har log qatorida request_id bo'ladi (R0-14).
    "config.observability.RequestIdMiddleware",
    # NFR-17 (#551): 5xx javoblar hisoblagichi (Redis daqiqalik kalit) — email ogohlantirish uchun.
    "apps.monitoring.alerts.ServerErrorCounterMiddleware",
    # Shaxsiy ma'lumot umumiy kompyuterning brauzer keshida qolmaydi (#320).
    "config.middleware.ApiNoStoreMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # AUTH-04: vaqtinchalik parol bilan faqat parol almashtirish sahifasi ochiq.
    "apps.accounts.middleware.PasswordChangeRequiredMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
    }
}

# AUTH-03/NFR-10: Argon2id birinchi — yangi xeshlar shu bilan;
# qolganlari faqat eski xeshlarni o'qish uchun.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {
        # Default atributlar (username, email) bizda yo'q — Hemis ID va FIO bilan solishtiriladi.
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
        "OPTIONS": {"user_attributes": ("hemis_id", "full_name")},
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --- Til va vaqt (SRS 2.3): o'zbek (lotin), Asia/Tashkent, bazada timestamptz ---
LANGUAGE_CODE = "uz"
LANGUAGES = [("uz", "O'zbekcha")]
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = env.optional("TIME_ZONE", "Asia/Tashkent")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Xavfsizlik (ARCHITECTURE: sessiya cookie + CSRF) ---
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    # Ochiq endpoint faqat aniq belgilanadi (CLAUDE.md 5.6).
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # AUTH-10 (#574): 403 `not_authenticated` javobida `code` maydoni.
    "EXCEPTION_HANDLER": "config.api.api_exception_handler",
    # Caddy ortida: X-Forwarded-For dagi oxirgi N proksi (prod'da 1). Throttle shu IP bo'yicha.
    "NUM_PROXIES": env.optional_int("TRUSTED_PROXY_COUNT", 0),
}

# OpenAPI (ADR-0003): sxema faqat xodimlarga; repodagi nusxa — docs/openapi.yaml.
SPECTACULAR_SETTINGS = {
    "TITLE": "MLab API",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SERVE_PERMISSIONS": ["config.api.IsStaffRole"],
    "COMPONENT_SPLIT_REQUEST": True,
    # Bir nomli turli tanlovlar (laboratoriya holati va urinish siyosati) — barqaror nomlar.
    "ENUM_NAME_OVERRIDES": {
        "PolicyEnum": ["on_time", "late", "practice", "closed"],
        "SubmissionPolicyEnum": ["on_time", "late", "practice"],
        "StatusEnum": "apps.sections.models.MembershipStatus",
        "SubmissionStatusEnum": "apps.grading.models.SubmissionStatus",
        # #414: urinish holati ("status") har javobda alohida Field — nom avvalgidek barqaror.
        "SubmissionOutStatusEnum": ["queued", "running", "done", "error"],
        # Mavjud nomlar barqaror (frontend `schema.d.ts`); #230 da yana bitta "mode" qo'shildi.
        "AiMaxModeEnum": "apps.courses.models.AiMode",
        "ModeEnum": "apps.sections.models.WindowMode",
        # ADM-03 (#315): tizim holati kartochkalari.
        "HealthEnum": ["ok", "warn", "fail"],
        "CheckEnum": ["ok", "fail"],
        "WorkKindEnum": ["lab", "independent"],
        # RPT-05 (#313): "Mening ma'lumotlarim" shu to'plamlarni qayta ishlatadi — nomlar barqaror.
        # Qiymatlar ro'yxati (`.values`) — serializer'lar ham shunday e'lon qilgan (yorliqsiz).
        "ActivityEventItemKindEnum": ["login", "logout", "page_view"],
        "LabEventKindEnum": ["paste", "paste_blocked", "tab_hidden"],
        "TutorStatusOutModeEnum": ["off", "guide", "explain", "full"],
        # MON-09 (#569): onlayn holatdagi faoliyat turi.
        "PresenceKindEnum": "apps.monitoring.models.PresenceKind",
    },
}

# SRS 7-bo'lim: joriy siyosat versiyasi (matn o'zgarsa — yangi versiya, qayta rozilik).
PRIVACY_POLICY_VERSION = "2026-11-22"
# AUTH-01: ro'yxatdan o'tish cheklovi (IP bo'yicha). Kompyuter xonasi bitta NAT ortida —
# kamida 60/soat.
AUTH_REGISTER_RATE = env.optional("AUTH_REGISTER_RATE", "60/hour")
# Havola orqali guruhga qo'shilish (I1-04): ko'rish — IP bo'yicha (sinf bitta NAT ortida — keng),
# so'rov yuborish — talaba bo'yicha.
SECTION_JOIN_PREVIEW_RATE = env.optional("SECTION_JOIN_PREVIEW_RATE", "600/hour")
SECTION_JOIN_RATE = env.optional("SECTION_JOIN_RATE", "30/hour")
# LAB-05: avtosaqlash — talaba bo'yicha (har 10 s + har ishga tushirish; bir nechta tab).
LAB_SAVE_RATE = env.optional("LAB_SAVE_RATE", "60/min")
LAB_EVENT_RATE = env.optional("LAB_EVENT_RATE", "120/min")
# MON-06: faollik (heartbeat 15 s + qadam/xato), talaba bo'yicha.
LAB_ACTIVITY_RATE = env.optional("LAB_ACTIVITY_RATE", "30/min")
# MON-09 (#569): onlayn holat heartbeat'i va sahifa almashishi, talaba bo'yicha
PRESENCE_RATE = env.optional("PRESENCE_RATE", "30/min")
# AGR-02: topshirish, talaba bo'yicha (bir vaqtda bitta ochiq urinish — model cheklovi)
LAB_SUBMIT_RATE = env.optional("LAB_SUBMIT_RATE", "10/min")
# AGR-08: variant tanlash HMAC kaliti; bo'sh bo'lsa SECRET_KEY dan hosil qilinadi.
VARIANT_SECRET = env.optional("VARIANT_SECRET", "")

# Avtobaholovchi (ADR-0007; I3-06). Navbat — Celery + Redis; sandbox faqat launcher orqali.
CELERY_BROKER_URL = env.optional("CELERY_BROKER_URL", REDIS_URL)
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_WORKER_CONCURRENCY = 2  # AGR-04: bir vaqtda 2 ta konteyner
# s: launcher kutish (`grading/sandbox.py: LAUNCHER_TIMEOUT` 90 s) + DB zaxirasi (#410).
# `grading/service.py: STALE_RUNNING` (180 s) bundan katta bo'lishi shart.
CELERY_TASK_TIME_LIMIT = 110
CELERY_TASK_SOFT_TIME_LIMIT = 100
CELERY_TASK_IGNORE_RESULT = True
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
# Beat (#203, #421): osilib qolgan `running` urinishlar va muddati o'tgan test urinishlari.
CELERY_BEAT_SCHEDULE = {
    "requeue-stale-submissions": {
        "task": "apps.grading.tasks.requeue_stale_submissions",
        "schedule": 60.0,
    },
    "finalize-expired-quizzes": {
        "task": "apps.courses.tasks.finalize_expired_quizzes",
        "schedule": 60.0,
    },
    # RPT-03 (#312): faollik jurnali saqlash muddati (kuniga bir marta)
    "purge-old-activity": {
        "task": "apps.monitoring.tasks.purge_old_activity",
        "schedule": 24 * 60 * 60.0,
    },
    # AI-06 (#552): AI murojaatlari saqlash muddati (SRS 7: 6 oy), kuniga bir marta
    "purge-old-tutor-requests": {
        "task": "apps.tutor.tasks.purge_old_tutor_requests",
        "schedule": 24 * 60 * 60.0,
    },
    # NFR-17 (#551): 5xx, navbat, sandbox va disk — chegaradan oshsa egasiga email
    "check-alerts": {
        "task": "apps.monitoring.tasks.check_alerts",
        "schedule": 60.0,
    },
}

# Email va ogohlantirish (NFR-17, ADM-03; #551). Prod'da ALERT_EMAIL_TO va EMAIL_HOST majburiy
# (prod.py); dev'da bo'sh — ogohlantirish o'chiq. SMTP paroli faqat env'dan (alerting.md).
EMAIL_HOST = env.optional("EMAIL_HOST", "")
EMAIL_PORT = env.optional_int("EMAIL_PORT", 587)
EMAIL_HOST_USER = env.optional("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env.optional("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env.boolean("EMAIL_USE_TLS", default=True)
EMAIL_TIMEOUT = 10  # s: SMTP osilsa beat vazifasi ham osilmasin
DEFAULT_FROM_EMAIL = env.optional("DEFAULT_FROM_EMAIL", EMAIL_HOST_USER or "mlab@localhost")
SERVER_EMAIL = DEFAULT_FROM_EMAIL
ALERT_EMAIL_TO = env.optional_list("ALERT_EMAIL_TO")
_EMAIL_RE = re.compile(r"[^@\s,]+@[^@\s,]+\.[^@\s,]+")
if any(not _EMAIL_RE.fullmatch(address) for address in ALERT_EMAIL_TO):
    raise ImproperlyConfigured("ALERT_EMAIL_TO: vergul bilan ajratilgan email manzillar")


def _positive(name: str, default: int) -> int:
    value = env.optional_int(name, default)
    if value < 1:
        raise ImproperlyConfigured(f"{name} musbat butun son bo'lishi kerak.")
    return value


# Chegaralar: 5 daqiqada 5xx soni; navbatdagi yozuvlar soni yoki eng eskisining kutishi (s);
# disk bo'sh joyi (%); bir turdagi ogohlantirish qayta yuborilishi (daqiqa).
ALERT_5XX_THRESHOLD = _positive("ALERT_5XX_THRESHOLD", 10)
ALERT_QUEUE_DEPTH = _positive("ALERT_QUEUE_DEPTH", 30)
ALERT_QUEUE_WAIT_SECONDS = _positive("ALERT_QUEUE_WAIT_SECONDS", 600)
ALERT_DISK_FREE_PERCENT = _positive("ALERT_DISK_FREE_PERCENT", 10)
ALERT_REPEAT_MINUTES = _positive("ALERT_REPEAT_MINUTES", 30)
# ADR-0014: yopiq kontent yo'q bo'lsa ham importga ruxsat (faqat CI va lokal; prod'da taqiq).
MLAB_CONTENT_PUBLIC_ONLY = env.boolean("MLAB_CONTENT_PUBLIC_ONLY", default=False)
SANDBOX_BACKEND = env.optional("SANDBOX_BACKEND", "launcher")
if SANDBOX_BACKEND not in ("launcher", "fake"):
    raise ImproperlyConfigured("SANDBOX_BACKEND: launcher yoki fake")
SANDBOX_LAUNCHER_URL = env.optional("SANDBOX_LAUNCHER_URL", "")
# #490: launcher `POST /run` uchun umumiy secret (launcher'da ham shu qiymat); prod'da majburiy.
SANDBOX_LAUNCHER_TOKEN = env.optional("SANDBOX_LAUNCHER_TOKEN", "")
# AI tutor (AI-04, AI-07; #228): fake — testlar va bulut; gemini — kalit majburiy (fail fast).
AI_PROVIDER = env.optional("AI_PROVIDER", "fake")
if AI_PROVIDER not in ("fake", "gemini"):
    raise ImproperlyConfigured("AI_PROVIDER: fake yoki gemini")
GEMINI_API_KEY = env.optional("GEMINI_API_KEY", "")  # optional() bo'sh joyni ham bo'sh deb oladi
if AI_PROVIDER == "gemini" and not GEMINI_API_KEY:
    raise ImproperlyConfigured("AI_PROVIDER=gemini uchun GEMINI_API_KEY majburiy")
GEMINI_MODEL = env.optional("GEMINI_MODEL", "gemini-2.5-flash")
if not re.fullmatch(r"[A-Za-z0-9._-]+", GEMINI_MODEL):  # URL yo'liga qo'yiladi
    raise ImproperlyConfigured("GEMINI_MODEL: faqat harf, raqam, '.', '_', '-'")
# AI-11 (#724): javob namunaviy yechimning shu ulushini ochsa — talabaga ko'rsatilmaydi (0..1].
AI_LEAK_THRESHOLD = env.optional_float("AI_LEAK_THRESHOLD", 0.4)
if not 0 < AI_LEAK_THRESHOLD <= 1:
    raise ImproperlyConfigured("AI_LEAK_THRESHOLD: 0 dan katta, 1 dan oshmaydigan son")
AI_TUTOR_RATE = env.optional("AI_TUTOR_RATE", "10/min")
# AI-05 (#230): kunlik limitlar (Asia/Tashkent kuni). SRS'da raqam yo'q — default, egasiga savol
# PROGRESS.md'da. Umumiy — xarajat nazorati (butun platforma bo'yicha).
AI_DAILY_LIMIT_PER_STUDENT = env.optional_int("AI_DAILY_LIMIT_PER_STUDENT", 30)
AI_DAILY_LIMIT_TOTAL = env.optional_int("AI_DAILY_LIMIT_TOTAL", 1000)
if AI_DAILY_LIMIT_PER_STUDENT < 1 or AI_DAILY_LIMIT_TOTAL < 1:
    raise ImproperlyConfigured("AI_DAILY_LIMIT_*: musbat butun son")
# #95: guruh yaratish — o'qituvchi bo'yicha.
SECTION_CREATE_RATE = env.optional("SECTION_CREATE_RATE", "30/hour")
# Hamma IP uchun umumiy chegara (taqsimlangan hujum, Argon2 xotira/CPU narxi).
AUTH_REGISTER_GLOBAL_RATE = env.optional("AUTH_REGISTER_GLOBAL_RATE", "300/hour")


def _validate_login_rate(name: str, value: str) -> str:
    # apps.accounts.lockout._PERIODS bilan bir xil: second | minute | hour (#421, NFR-16).
    if not re.fullmatch(r"[1-9][0-9]*/(second|minute|hour)", value):
        raise ImproperlyConfigured(
            f"{name}: '<musbat son>/(second|minute|hour)' formatida bo'lishi kerak"
        )
    return value


# AUTH-02: login so'rovlari IP bo'yicha (Hemis ID + IP lockout'dan tashqari; xona bitta NAT ortida).
AUTH_LOGIN_RATE = _validate_login_rate(
    "AUTH_LOGIN_RATE", env.optional("AUTH_LOGIN_RATE", "120/minute")
)
# Umumiy XATO loginlar chegarasi: bloklamaydi, `auth.global_rate_exceeded` ogohlantirishi (#546).
AUTH_LOGIN_GLOBAL_RATE = _validate_login_rate(
    "AUTH_LOGIN_GLOBAL_RATE", env.optional("AUTH_LOGIN_GLOBAL_RATE", "600/minute")
)
# #546: Hemis ID bo'yicha xatolar, IP'dan qat'i nazar (ko'p IP'dan bitta akkauntni taxminlash).
AUTH_LOGIN_HEMIS_ID_RATE = _validate_login_rate(
    "AUTH_LOGIN_HEMIS_ID_RATE", env.optional("AUTH_LOGIN_HEMIS_ID_RATE", "30/hour")
)
# AUTH-04: parol almashtirish urinishlari (foydalanuvchi bo'yicha; eski parolni taxminlashga).
AUTH_CHANGE_PASSWORD_RATE = env.optional("AUTH_CHANGE_PASSWORD_RATE", "10/hour")
# AUTH-04: tiklovchi bo'yicha (o'qituvchi bir guruhni bemalol; ommaviy tiklashga qarshi).
AUTH_RESET_PASSWORD_RATE = env.optional("AUTH_RESET_PASSWORD_RATE", "60/hour")
# AUTH-05: o'qituvchi akkauntlarini yaratish, yaratuvchi bo'yicha.
AUTH_INSTRUCTOR_CREATE_RATE = env.optional("AUTH_INSTRUCTOR_CREATE_RATE", "30/hour")
# GRD-03 (#303): yakuniy ballni tasdiqlash/o'zgartirish, o'qituvchi bo'yicha.
GRADE_CONFIRM_RATE = env.optional("GRADE_CONFIRM_RATE", "120/hour")
GRADEBOOK_EXPORT_RATE = env.optional("GRADEBOOK_EXPORT_RATE", "60/hour")
# NFR-16 (#437): test, tushunish savoli, limit, xabar, e'lon va guruh chati cheklovlari.
QUIZ_START_RATE = env.optional("QUIZ_START_RATE", "30/hour")
QUIZ_ANSWERS_RATE = env.optional("QUIZ_ANSWERS_RATE", "60/min")
QUIZ_SUBMIT_RATE = env.optional("QUIZ_SUBMIT_RATE", "30/hour")
# CNT-12 (#570): ma'ruza qadami progressi, talaba bo'yicha
LECTURE_PROGRESS_RATE = env.optional("LECTURE_PROGRESS_RATE", "60/min")
SUBMISSION_ANSWERS_RATE = env.optional("SUBMISSION_ANSWERS_RATE", "30/hour")
INSTRUCTOR_LIMIT_RATE = env.optional("INSTRUCTOR_LIMIT_RATE", "60/hour")
SECTION_MESSAGE_RATE = env.optional("SECTION_MESSAGE_RATE", "60/min")
SECTION_ANNOUNCEMENT_RATE = env.optional("SECTION_ANNOUNCEMENT_RATE", "60/hour")
SECTION_CHAT_RATE = env.optional("SECTION_CHAT_RATE", "60/min")
# AUTH-09 (#365): profil va rasmni o'zgartirish (PATCH/PUT/DELETE), foydalanuvchi bo'yicha
PROFILE_UPDATE_RATE = env.optional("PROFILE_UPDATE_RATE", "30/hour")
# RPT-03 (#312): sahifa ko'rish cheklovi (foydalanuvchi bo'yicha) va jurnal saqlash muddati
ACTIVITY_EVENT_RATE = env.optional("ACTIVITY_EVENT_RATE", "60/min")
# GRD-05 (#306): sertifikat PDF yuklash, talaba bo'yicha (PDF yaratish CPU talab qiladi)
CERTIFICATE_DOWNLOAD_RATE = env.optional("CERTIFICATE_DOWNLOAD_RATE", "30/hour")
# GRD-06 (#307): ochiq tekshirish sahifasi, IP bo'yicha (kompyuter xonasi/ish beruvchi NAT ortida)
CERTIFICATE_VERIFY_RATE = env.optional("CERTIFICATE_VERIFY_RATE", "300/hour")
ACTIVITY_RETENTION_DAYS = env.optional_int("ACTIVITY_RETENTION_DAYS", 365)
# AI-06 (#552): AI murojaatlari `created_at` dan shuncha kun saqlanadi (SRS 7: 6 oy)
AI_RETENTION_DAYS = env.optional_int("AI_RETENTION_DAYS", 183)
# Sessiya 12 soat (kompyuter xonasida unutilgan sessiya uzoq yashamasin).
SESSION_COOKIE_AGE = 12 * 60 * 60
# Lockout (5 xato -> 15 daqiqa) API va Django Admin login'ida bir xil ishlaydi.
AUTHENTICATION_BACKENDS = ["apps.accounts.backends.LockoutModelBackend"]

# --- Loglar (NFR-17, R0-14): stdout'ga bir qator JSON; maskalash formatter'da ---
LOG_LEVEL = env.optional("LOG_LEVEL", "INFO").upper()
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"json": {"()": "config.observability.JsonFormatter"}},
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
            "formatter": "json",
        }
    },
    "root": {"handlers": ["console"], "level": LOG_LEVEL},
    "loggers": {
        # Django'ning o'z handler'lari o'rniga root (JSON) ishlatiladi — qatorlar takrorlanmaydi.
        "django": {"handlers": [], "level": LOG_LEVEL, "propagate": True},
        "django.server": {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
    },
}
