"""Application settings. Secret values are read from environment variables (or from the .env file)."""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def env_flag(name):
    return os.environ.get(name, "0").lower() in ("1", "true", "yes")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

    # SQLite database stored in the "instance" folder (no database server needed).
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///" + str(BASE_DIR / "instance" / "gymshop.db"))

    ACTIVITY_LOG_FILE = os.environ.get("ACTIVITY_LOG_FILE", str(BASE_DIR / "logs" / "activity.log"))

    UPLOAD_FOLDER = BASE_DIR / "gymshop" / "static" / "uploads" / "products"
    MAX_CONTENT_LENGTH = 12 * 1024 * 1024  # uploads larger than 12 MB are rejected
    ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

    # Stripe test key. When it is empty, card payments are hidden and only cash on delivery is offered.
    STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY", "")
    CURRENCY = "ron"

    # ---------- Security ----------
    CSRF_ENABLED = True
    CAPTCHA_ENABLED = True  # image CAPTCHA on the login and register forms
    RATE_LIMIT_ENABLED = True
    RATE_LIMIT_PER_MINUTE = 100  # requests allowed per IP address per minute

    # On PythonAnywhere the site runs behind a proxy: the real IP and https come in X-Real-IP / X-Forwarded-Proto.
    BEHIND_PROXY = env_flag("BEHIND_PROXY")

    # Cookies: not readable from JavaScript, not sent by other sites, only over https in production.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = env_flag("SESSION_COOKIE_SECURE")
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret-key"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    STRIPE_SECRET_KEY = "sk_test_fake"
    # Switched off for most tests (tests send forms directly); tests/test_security.py switches them on.
    CSRF_ENABLED = False
    CAPTCHA_ENABLED = False
    RATE_LIMIT_ENABLED = False
