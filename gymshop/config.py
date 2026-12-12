"""Application settings. Secret values are read from environment variables (or from the .env file)."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

    # SQLite database stored in the "instance" folder (no database server needed).
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + str(BASE_DIR / "instance" / "gymshop.db")
    )

    ACTIVITY_LOG_FILE = os.environ.get("ACTIVITY_LOG_FILE", str(BASE_DIR / "logs" / "activity.log"))

    UPLOAD_FOLDER = BASE_DIR / "gymshop" / "static" / "uploads" / "products"
    MAX_CONTENT_LENGTH = 12 * 1024 * 1024  # uploads larger than 12 MB are rejected
    ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

    # Stripe test key. When it is empty, card payments are hidden and only cash on delivery is offered.
    STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY", "")
    CURRENCY = "ron"


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret-key"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    STRIPE_SECRET_KEY = "sk_test_fake"
