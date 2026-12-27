"""boboxyun 设置。

安全相关的默认值说明（都可以用环境变量覆盖）：
  BOBOXYUN_STORAGE_ROOT    文件存储根目录，默认 D:\\BoBoxCloud
  BOBOXYUN_MAX_UPLOAD_BYTES 单文件上限，默认 2GB
  BOBOXYUN_DEBUG           默认 False（出错不暴露堆栈）
  BOBOXYUN_HTTPS           默认 False；对外暴露到公网并走 HTTPS 时设为 1
  BOBOXYUN_SECRET_KEY      不设置则自动生成并写入 .secret_key（权限 600）
  BOBOXYUN_ALLOWED_HOSTS   默认 127.0.0.1,localhost
"""
from __future__ import annotations

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _default_storage_root() -> str:
    if os.name == "nt":
        return r"D:\BoBoxCloud"
    return "/srv/boboxyun"


# ---------------------------------------------------------------- 核心
DEBUG = _env_bool("BOBOXYUN_DEBUG", False)

ALLOWED_HOSTS = [
    h.strip()
    for h in os.environ.get("BOBOXYUN_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
    if h.strip()
]

# 反向代理 / 内网穿透时，需要信任的 Origin（否则登录 POST 会被 CSRF 拦 403）
# 例：BOBOXYUN_CSRF_TRUSTED_ORIGINS=https://*.trycloudflare.com
CSRF_TRUSTED_ORIGINS = [
    o.strip()
    for o in os.environ.get("BOBOXYUN_CSRF_TRUSTED_ORIGINS", "").split(",")
    if o.strip()
]

# 只有明确声明「在受信任的反向代理后面」时才信任 X-Forwarded-Proto
if _env_bool("BOBOXYUN_TRUST_PROXY", False):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# SECRET_KEY 不进代码库：优先环境变量，其次本地文件，最后自动生成
SECRET_KEY = os.environ.get("BOBOXYUN_SECRET_KEY", "").strip()
if not SECRET_KEY:
    _key_file = BASE_DIR / ".secret_key"
    if _key_file.exists():
        SECRET_KEY = _key_file.read_text(encoding="utf-8").strip()
    else:
        SECRET_KEY = secrets.token_urlsafe(64)
        try:
            _key_file.write_text(SECRET_KEY, encoding="utf-8")
            os.chmod(_key_file, 0o600)
        except OSError:
            pass  # 只读环境下降级为进程内随机 key

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "files.apps.FilesConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "boboxyun.urls"
WSGI_APPLICATION = "boboxyun.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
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

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "boboxyun-auth-throttle",
    }
}

# ---------------------------------------------------------------- 密码安全
# 只用单向哈希（不可逆），绝不保存、绝不返回、绝不记录明文。
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# 强度参数：BCryptSHA256PasswordHasher 默认 rounds=12，无需额外调整。

# ---------------------------------------------------------------- 会话 / Cookie
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 8 * 60 * 60          # 8 小时
SESSION_SAVE_EVERY_REQUEST = True        # 活跃即续期
SESSION_EXPIRE_AT_BROWSER_CLOSE = False

# 只有走 HTTPS 时才开 Secure cookie（本机 http://127.0.0.1 开了会登录不上）
_https = _env_bool("BOBOXYUN_HTTPS", False)
SESSION_COOKIE_SECURE = _https
CSRF_COOKIE_SECURE = _https
SECURE_SSL_REDIRECT = _https
SECURE_HSTS_SECONDS = 31536000 if _https else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = _https
SECURE_HSTS_PRELOAD = False

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# ---------------------------------------------------------------- 文件存储
BOBOXYUN_STORAGE_ROOT = Path(
    os.environ.get("BOBOXYUN_STORAGE_ROOT", _default_storage_root())
)
BOBOXYUN_MAX_UPLOAD_BYTES = int(
    os.environ.get("BOBOXYUN_MAX_UPLOAD_BYTES", str(2 * 1024**3))
)

# 大于 5MB 的上传交给临时文件（避免占内存）
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

# ---------------------------------------------------------------- 登录
LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/files/"
LOGOUT_REDIRECT_URL = "/login/"

# 登录失败限速：5 次 / 15 分钟窗口，锁 15 分钟
BOBOXYUN_LOGIN_MAX_FAILURES = int(os.environ.get("BOBOXYUN_LOGIN_MAX_FAILURES", "5"))
BOBOXYUN_LOGIN_LOCK_SECONDS = int(os.environ.get("BOBOXYUN_LOGIN_LOCK_SECONDS", "900"))

# ---------------------------------------------------------------- 其他
LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# 日志中不允许出现密码等敏感字段
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "WARNING"},
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
        # 上传过程的诊断日志（文件名 / 大小 / 实际写入字节数）
        "files": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}
