"""Protections applied to every request: CSRF, rate limiting, blocked paths and security headers.

register_security(app) connects them to the application:
    before each request -> block scanners, limit requests per IP, check the CSRF token
    after each request  -> add the security headers (Content-Security-Policy, HSTS, ...)
"""

import hmac
import secrets
import time
from collections import deque

from flask import current_app, request, session
from markupsafe import Markup

from .exceptions import AppError, NotFoundError
from .services.activity_logger import WARNING

CSRF_SESSION_KEY = "csrf_token"
CSRF_FIELD_NAME = "csrf_token"
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

# Requests that only attack scanners make (the Flask equivalent of the .htaccess rules):
# hidden files (.env, .git, .htaccess), source code, databases, logs and well-known admin tools.
BLOCKED_EXTENSIONS = (".py", ".db", ".sqlite", ".sql", ".log", ".bak", ".php", ".ini")
BLOCKED_FOLDERS = {"instance", "logs", "wp-admin", "phpmyadmin"}

SECURITY_HEADERS = {
    # Only files from this site (plus Google Fonts) can be loaded; no inline scripts, no frames.
    "Content-Security-Policy": (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' data:; "
        "form-action 'self' https://checkout.stripe.com; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "object-src 'none'"
    ),
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), usb=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}


class CsrfError(AppError):
    status_code = 400
    default_message = "Formularul a expirat sau nu este valid. Reîncarcă pagina și încearcă din nou."


class TooManyRequestsError(AppError):
    status_code = 429
    default_message = "Prea multe cereri. Te rugăm să aștepți un minut și să încerci din nou."


class RateLimiter:
    """Allows at most `limit` requests per `window` seconds for each key (IP address).

    For every IP we keep the times of its recent requests; older ones are forgotten.
    """

    def __init__(self, limit, window=60):
        self.limit = limit
        self.window = window
        self.requests = {}

    def is_allowed(self, key, now=None):
        now = time.monotonic() if now is None else now
        recent = self.requests.setdefault(key, deque())
        while recent and recent[0] <= now - self.window:
            recent.popleft()
        if len(recent) >= self.limit:
            return False
        recent.append(now)
        return True

    def reset(self):
        self.requests.clear()


def client_ip():
    """The visitor's IP. Behind the hosting proxy (PythonAnywhere) the real IP is sent in X-Real-IP."""
    if current_app.config["BEHIND_PROXY"]:
        return request.headers.get("X-Real-IP") or request.remote_addr or "-"
    return request.remote_addr or "-"


def is_blocked_path(path):
    segments = [segment for segment in path.lower().split("/") if segment]
    return any(segment.startswith(".") or segment.endswith(BLOCKED_EXTENSIONS) for segment in segments) or bool(
        segments and segments[0] in BLOCKED_FOLDERS
    )


def get_csrf_token():
    """A random token kept in the session; every form sends it back in a hidden field."""
    if CSRF_SESSION_KEY not in session:
        session[CSRF_SESSION_KEY] = secrets.token_urlsafe(32)
    return session[CSRF_SESSION_KEY]


def csrf_field():
    """Hidden form field, used in templates as {{ csrf_field() }}."""
    return Markup(f'<input type="hidden" name="{CSRF_FIELD_NAME}" value="{get_csrf_token()}">')


def check_csrf_token():
    expected = session.get(CSRF_SESSION_KEY, "")
    received = request.form.get(CSRF_FIELD_NAME, "")
    # compare_digest takes the same time for any input, so the token can not be guessed character by character.
    if not expected or not hmac.compare_digest(expected.encode(), received.encode()):
        raise CsrfError()


def register_security(app):
    from .helpers import log_activity  # imported here to avoid a circular import

    rate_limiter = RateLimiter(app.config["RATE_LIMIT_PER_MINUTE"])
    app.extensions["rate_limiter"] = rate_limiter

    @app.before_request
    def block_suspicious_paths():
        if is_blocked_path(request.path):
            log_activity("SUSPICIOUS_REQUEST", level=WARNING, path=request.path)
            raise NotFoundError("Pagina căutată nu există.")

    @app.before_request
    def limit_requests():
        if not app.config["RATE_LIMIT_ENABLED"] or request.endpoint == "static":
            return
        if not rate_limiter.is_allowed(client_ip()):
            log_activity("RATE_LIMIT_EXCEEDED", level=WARNING, path=request.path)
            raise TooManyRequestsError()

    @app.before_request
    def protect_forms():
        if app.config["CSRF_ENABLED"] and request.method in UNSAFE_METHODS:
            try:
                check_csrf_token()
            except CsrfError:
                log_activity("CSRF_REJECTED", level=WARNING, path=request.path)
                raise

    @app.after_request
    def add_security_headers(response):
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        return response

    app.add_template_global(csrf_field)
