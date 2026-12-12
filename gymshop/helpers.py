"""Small helpers shared by the controllers."""

import re
import secrets
from functools import wraps
from pathlib import Path

from flask import current_app, request
from flask_login import current_user

from .exceptions import ForbiddenError, ValidationError
from .services.activity_logger import WARNING, ActivityLogger

ROMANIAN_LETTERS = str.maketrans("ăâîșşțţĂÂÎȘŞȚŢ", "aaissttAAISSTT")


def slugify(text):
    """'Creatină Monohidrat 300g' -> 'creatina-monohidrat-300g' (used in product URLs)."""
    text = text.translate(ROMANIAN_LETTERS).lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def log_activity(action, level="INFO", **details):
    """Write a user action in the activity log, together with the user and the IP address."""
    user = f"{current_user.email} (#{current_user.id})" if current_user.is_authenticated else "guest"
    ActivityLogger(current_app.config["ACTIVITY_LOG_FILE"]).log(
        action, user=user, ip=request.remote_addr or "-", details=details, level=level
    )


def admin_required(view):
    """Decorator: the page can be opened only by users with the admin role."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            return current_app.login_manager.unauthorized()
        if not current_user.is_admin:
            log_activity("ACCESS_DENIED", level=WARNING, path=request.path)
            raise ForbiddenError()
        return view(*args, **kwargs)

    return wrapper


def is_safe_redirect(target):
    """Only allow redirects to pages of this site (e.g. the ?next= parameter after login)."""
    return bool(target) and target.startswith("/") and not target.startswith("//")


def save_product_image(file):
    """Save an uploaded product image under a random name and return its path inside /static."""
    extension = Path(file.filename or "").suffix.lower().lstrip(".")
    allowed = current_app.config["ALLOWED_IMAGE_EXTENSIONS"]
    if extension not in allowed:
        raise ValidationError({"image": "Sunt acceptate doar imagini: " + ", ".join(sorted(allowed)) + "."})

    folder = Path(current_app.config["UPLOAD_FOLDER"])
    folder.mkdir(parents=True, exist_ok=True)
    file_name = f"{secrets.token_hex(16)}.{extension}"
    file.save(folder / file_name)
    return f"uploads/products/{file_name}"


def delete_product_image(image_path):
    """Delete an uploaded image (the images shipped with the site are never deleted)."""
    if image_path and image_path.startswith("uploads/products/"):
        file = Path(current_app.config["UPLOAD_FOLDER"]) / Path(image_path).name
        file.unlink(missing_ok=True)
