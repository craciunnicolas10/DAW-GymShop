"""Small helpers shared by the controllers."""

import re
import secrets
import unicodedata
from functools import wraps
from pathlib import Path

from flask import current_app, request
from flask_login import current_user

from .exceptions import ForbiddenError, ValidationError
from .services.activity_logger import WARNING, ActivityLogger
from .services.image_sanitizer import ImageSanitizer, UnsafeImageError


def slugify(text):
    """'Creatine Monohydrate 300g' -> 'creatine-monohydrate-300g' (used in product URLs)."""
    # NFKD splits an accented letter into the plain letter and the accent; encode() then drops the accent.
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def client_ip():
    """The visitor's IP. Behind the hosting proxy (PythonAnywhere) the real IP is sent in X-Real-IP."""
    if current_app.config["BEHIND_PROXY"]:
        return request.headers.get("X-Real-IP") or request.remote_addr or "-"
    return request.remote_addr or "-"


def log_activity(action, level="INFO", **details):
    """Write a user action in the activity log, together with the user and the IP address."""
    user = f"{current_user.email} (#{current_user.id})" if current_user.is_authenticated else "guest"
    ActivityLogger(current_app.config["ACTIVITY_LOG_FILE"]).log(
        action, user=user, ip=client_ip(), details=details, level=level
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
    # Browsers read both "//site.com" and "/\\site.com" as links to another site.
    return target.startswith("/") and not target.startswith(("//", "/\\"))


def save_product_image(file):
    """Check, clean and save an uploaded product image; return its path inside /static.

    1. the extension must be allowed (jpg, jpeg, png, webp); the 12 MB limit is set in config.py;
    2. the content must be a real image without hidden data (see services/image_sanitizer.py);
    3. the cleaned image is saved as .webp under a random name, so the original name is never used.
    """
    extension = Path(file.filename or "").suffix.lower().lstrip(".")
    allowed = current_app.config["ALLOWED_IMAGE_EXTENSIONS"]
    if extension not in allowed:
        log_activity("UPLOAD_REJECTED", level=WARNING, file=file.filename, reason="extension")
        raise ValidationError({"image": "Only these image types are accepted: " + ", ".join(sorted(allowed)) + "."})

    try:
        clean_data = ImageSanitizer().clean(file.read())
    except UnsafeImageError as error:
        log_activity("UPLOAD_REJECTED", level=WARNING, file=file.filename, reason=str(error))
        raise ValidationError({"image": str(error)}) from error

    folder = Path(current_app.config["UPLOAD_FOLDER"])
    folder.mkdir(parents=True, exist_ok=True)
    file_name = f"{secrets.token_hex(16)}.webp"
    (folder / file_name).write_bytes(clean_data)
    return f"uploads/products/{file_name}"


def delete_product_image(image_path):
    """Delete an uploaded image (the images shipped with the site are never deleted)."""
    if image_path and image_path.startswith("uploads/products/"):
        file = Path(current_app.config["UPLOAD_FOLDER"]) / Path(image_path).name
        file.unlink(missing_ok=True)
