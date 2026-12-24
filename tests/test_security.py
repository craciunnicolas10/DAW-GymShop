"""Security tests: CSRF, XSS, SQL injection, uploads, steganography, rate limiting, CAPTCHA, headers."""

import io

import pytest
from PIL import Image

from gymshop.models import Product
from gymshop.security import RateLimiter, is_blocked_path
from gymshop.services import captcha
from gymshop.services.image_sanitizer import ImageSanitizer, UnsafeImageError

PRODUCT_FORM = {
    "name": "Produs Imagine Test",
    "category_id": "1",
    "brand_id": "1",
    "description": "Produs folosit pentru testarea încărcării de imagini.",
    "price": "10",
    "stock": "1",
}


def make_image(image_format="PNG", size=(40, 40), color=(200, 30, 30)):
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format=image_format)
    return buffer.getvalue()


def login_admin(client):
    client.post("/login", data={"email": "admin@gymshop.test", "password": "Admin123!"})


# ---------- CSRF ----------


def test_forms_without_csrf_token_are_rejected(app, client, read_log):
    app.config["CSRF_ENABLED"] = True
    response = client.post("/cart/add", data={"product_id": 1, "quantity": 1})
    assert response.status_code == 400
    assert "| CSRF_REJECTED |" in read_log()


def test_forms_with_csrf_token_are_accepted(app, client):
    app.config["CSRF_ENABLED"] = True
    page = client.get("/products/creatina-monohidrat-300g").get_data(as_text=True)
    assert 'name="csrf_token"' in page
    with client.session_transaction() as session:
        token = session["csrf_token"]

    response = client.post("/cart/add", data={"product_id": 1, "quantity": 1, "csrf_token": token})
    assert response.status_code == 302


# ---------- XSS and SQL injection ----------


def test_user_input_is_escaped_in_pages(client):
    page = client.get("/products/?search=<script>alert(1)</script>").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page


def test_sql_injection_in_search_is_treated_as_text(client):
    response = client.get("/products/?search=' OR 1=1 --")
    assert response.status_code == 200
    assert "0 produse găsite" in response.get_data(as_text=True)


def test_sql_injection_in_login_does_not_log_in(client):
    response = client.post("/login", data={"email": "' OR '1'='1' --@x.ro", "password": "' OR '1'='1"})
    assert response.status_code == 422
    assert client.get("/orders").status_code == 302  # still a guest


# ---------- Uploads ----------


def test_files_over_12_mb_are_rejected(client):
    login_admin(client)
    big_file = (io.BytesIO(b"0" * (13 * 1024 * 1024)), "big.png")
    response = client.post(
        "/admin/products/new", data={**PRODUCT_FORM, "image": big_file}, content_type="multipart/form-data"
    )
    assert response.status_code == 413


def test_text_file_renamed_to_jpg_is_rejected(client, read_log):
    login_admin(client)
    fake = (io.BytesIO(b"this is plain text, not a picture"), "photo.jpg")
    response = client.post(
        "/admin/products/new", data={**PRODUCT_FORM, "image": fake}, content_type="multipart/form-data"
    )
    assert response.status_code == 422
    assert "| UPLOAD_REJECTED |" in read_log()


def test_valid_image_is_cleaned_and_saved_as_webp(app, client):
    login_admin(client)
    image = (io.BytesIO(make_image("PNG")), "photo.png")
    client.post("/admin/products/new", data={**PRODUCT_FORM, "image": image}, content_type="multipart/form-data")

    product = Product.query.filter_by(slug="produs-imagine-test").one()
    assert product.image_path.startswith("uploads/products/") and product.image_path.endswith(".webp")
    saved_file = app.config["UPLOAD_FOLDER"] / product.image_path.split("/")[-1]
    assert Image.open(saved_file).format == "WEBP"


# ---------- Steganography ----------


@pytest.mark.parametrize("image_format", ["PNG", "JPEG", "WEBP"])
def test_image_with_appended_hidden_data_is_rejected(image_format):
    data = make_image(image_format) + b"hidden message appended after the end of the image"
    with pytest.raises(UnsafeImageError):
        ImageSanitizer().clean(data)


def test_metadata_is_removed_from_images():
    exif = Image.Exif()
    exif[0x010E] = "secret message in the description"  # ImageDescription tag
    buffer = io.BytesIO()
    Image.new("RGB", (40, 40), (10, 120, 10)).save(buffer, format="JPEG", exif=exif)

    clean = Image.open(io.BytesIO(ImageSanitizer().clean(buffer.getvalue())))

    assert clean.format == "WEBP"
    assert len(clean.getexif()) == 0


def test_data_hidden_in_pixel_bits_is_destroyed():
    """Hide a message in the lowest bit of every pixel (classic LSB steganography) and check it is gone."""
    message_bits = [int(bit) for byte in b"secret" for bit in f"{byte:08b}"]
    image = Image.new("L", (64, 64), 128)
    image.putdata([(128 & ~1) | message_bits[index % len(message_bits)] for index in range(64 * 64)])
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")

    clean = Image.open(io.BytesIO(ImageSanitizer().clean(buffer.getvalue()))).convert("L")
    recovered_bits = [pixel & 1 for pixel in clean.tobytes()[: len(message_bits)]]

    assert recovered_bits != message_bits


# ---------- Rate limiting ----------


def test_rate_limiter_allows_100_requests_per_minute():
    limiter = RateLimiter(limit=100, window=60)
    assert all(limiter.is_allowed("1.2.3.4", now=1) for _ in range(100))
    assert not limiter.is_allowed("1.2.3.4", now=2)
    assert limiter.is_allowed("5.6.7.8", now=2)  # other visitors are not affected
    assert limiter.is_allowed("1.2.3.4", now=62)  # one minute later the visitor can continue


def test_too_many_requests_get_status_429(app, client, read_log):
    app.config["RATE_LIMIT_ENABLED"] = True
    app.extensions["rate_limiter"].limit = 3

    statuses = [client.get("/about").status_code for _ in range(4)]

    assert statuses == [200, 200, 200, 429]
    assert "| RATE_LIMIT_EXCEEDED |" in read_log()


# ---------- CAPTCHA ----------

REGISTER_FORM = {
    "full_name": "Robot Test",
    "email": "robot@gymshop.test",
    "password": "Parola123",
    "password_confirmation": "Parola123",
}


def test_register_needs_the_captcha_answer(app, client, monkeypatch):
    app.config["CAPTCHA_ENABLED"] = True
    monkeypatch.setattr(captcha, "generate_text", lambda: "AB3CD")

    page = client.get("/register").get_data(as_text=True)
    assert 'src="data:image/png;base64,' in page

    wrong = client.post("/register", data={**REGISTER_FORM, "captcha": "XXXXX"})
    assert wrong.status_code == 422
    assert "Codul din imagine nu este corect" in wrong.get_data(as_text=True)

    # the form with the error shows a new CAPTCHA; its answer is again "AB3CD" because generate_text is replaced
    correct = client.post("/register", data={**REGISTER_FORM, "captcha": "ab3cd"})
    assert correct.status_code == 302


def test_captcha_answer_is_hashed_and_checked_only_once(monkeypatch):
    monkeypatch.setattr(captcha, "generate_text", lambda: "AB3CD")
    session = {}
    captcha.new_challenge(session, "secret-key")
    old_cookie = dict(session)
    assert "AB3CD" not in str(session)

    assert captcha.check_answer(session, "secret-key", "ab3cd")
    assert not captcha.check_answer(old_cookie, "secret-key", "ab3cd")  # an old cookie can not be used again


def test_expired_captcha_is_rejected(monkeypatch):
    monkeypatch.setattr(captcha, "generate_text", lambda: "AB3CD")
    session = {}
    captcha.new_challenge(session, "secret-key")
    session[captcha.SESSION_KEY]["expires"] = 0
    assert not captcha.check_answer(session, "secret-key", "AB3CD")


# ---------- Security headers, cookies and blocked paths ----------


def test_security_headers_are_sent(client):
    headers = client.get("/").headers
    assert "default-src 'self'" in headers["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["Strict-Transport-Security"].startswith("max-age=")
    assert "Referrer-Policy" in headers and "Permissions-Policy" in headers


def test_session_cookie_is_http_only(client):
    client.post("/cart/add", data={"product_id": 1, "quantity": 1})
    cookie = client.get_cookie("session")
    assert cookie.http_only
    assert cookie.same_site == "Lax"


@pytest.mark.parametrize(
    "path", ["/.env", "/.git/config", "/run.py", "/instance/gymshop.db", "/logs/activity.log", "/wp-admin/"]
)
def test_sensitive_paths_are_blocked_and_logged(client, read_log, path):
    assert client.get(path).status_code == 404
    assert "| SUSPICIOUS_REQUEST |" in read_log()


def test_normal_paths_are_not_blocked():
    assert not is_blocked_path("/admin/logs/download")
    assert not is_blocked_path("/products/creatina-monohidrat-300g")
