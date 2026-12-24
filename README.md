# GymShop

GymShop is an online store for gym supplements: creatine, protein, pre-workout, amino acids and vitamins. It is built with **Python + Flask**. The code uses an MVC + Repository architecture and is kept as simple as possible.

## Features

- Product catalog with categories, search, sorting and a details page for each product
- Image carousel on the home page and CSS animations
- Registration and login, with passwords stored as hashes
- Role based authorization: `customer` and `admin`
- Shopping cart stored in the session, checkout and order history
- Online card payments with **Stripe Checkout** (test mode), or cash on delivery
- Admin area with:
  - a dashboard
  - products (add, edit, delete, image upload)
  - order statuses
  - the activity log
- Activity log: user actions are written to `logs/activity.log`. You can read, filter and download it from **Admin → Activity log**.
- SEO:
  - title, description, canonical and Open Graph tags on every page
  - JSON-LD data for products
  - `robots.txt` and `sitemap.xml`
- Responsive layout for desktop, tablet and phone
- Security: CSRF, XSS and SQL injection protection, safe uploads, steganography filtering, rate limiting,
  CAPTCHA, security headers and `.htaccess` rules (see [Security](#security))
- 89 automated tests (pytest) and a style check (Ruff) run by GitHub Actions on every push

## Tech stack

| Part | Technology |
|------|------------|
| Backend | Python 3.12+, Flask 3, Flask-Login |
| Database | SQLite through Flask-SQLAlchemy (any SQL database works via `DATABASE_URL`) |
| Payments | Stripe Checkout (official `stripe` library) |
| Images | Pillow (CAPTCHA images, upload checks and cleaning) |
| Frontend | Jinja templates, plain CSS (4 files) and plain JavaScript |
| Tests / CI | pytest, Ruff, Lighthouse, GitHub Actions |
| Apache | Docker Compose setup that runs the site behind Apache, for the `.htaccess` rules |

## Project structure

```
gymshop/
  __init__.py          create_app(): configuration, controllers, error pages, `flask init-db` command
  config.py            settings (read from .env)
  extensions.py        database and login manager
  exceptions.py        AppError and its subclasses (404, 403, 422, 502)
  models.py            BaseModel and the tables: Role, User, Category, Brand, Product, Order, OrderItem
  repositories.py      RepositoryInterface, BaseRepository and one repository per table
  validators.py        FormValidator (form checks)
  helpers.py           slugify, log_activity, admin_required, image upload
  security.py          CSRF, rate limiter, blocked paths, security headers
  seed.py              demo data
  services/
    cart.py            Cart (shopping cart in the session)
    activity_logger.py ActivityLogger (writes and reads the log file)
    payment.py         PaymentGateway interface and StripePaymentGateway
    captcha.py         image CAPTCHA for login and registration
    image_sanitizer.py ImageSanitizer (checks uploads and removes hidden data)
  controllers/         one Blueprint per area: main, products, auth, cart, orders, admin
  templates/           Jinja pages (views)
  static/              css, js, images, uploads
tests/                 pytest tests
run.py                 entry point (exports `app`)
.htaccess              access rules for the Apache server
docker-compose.yml     starts the site behind Apache (settings in docker/apache.conf)
ruff.toml              code style and naming rules
```

How a request flows: **URL → controller (Blueprint) → repository → model / database → template (view)**.

## Naming conventions

Everything is in English (code, comments, page texts, error messages and commits), following each language's official style guide:

| Language | Convention | Examples |
|----------|------------|----------|
| Python (PEP 8) | classes in `PascalCase` | `ProductRepository`, `ImageSanitizer`, `RateLimiter` |
| | functions, methods and variables in `snake_case` | `get_featured()`, `save_product_image()`, `shipping_address` |
| | constants in `UPPER_CASE` | `MAX_QUANTITY_PER_PRODUCT`, `RATE_LIMIT_PER_MINUTE` |
| JavaScript | classes in `PascalCase`, variables and methods in `camelCase` | `Carousel`, `navToggle`, `bindEvents()` |
| CSS | classes in `kebab-case` (BEM) | `product-card__title`, `button--small` |
| Database | tables and columns in `snake_case` | `order_items.unit_price` |

Ruff checks these rules automatically (`ruff check .`); CI fails if a name breaks them.

## Database (3NF)

`roles 1-N users 1-N orders 1-N order_items N-1 products N-1 categories`. Products also have an N-1 link to `brands`.

- Every table has one primary key.
- No column depends on another non-key column. For example, the brand country lives in `brands`, not in `products`.
- `order_items` stores the price at the time of the order, so later price changes do not alter old orders.

## Running locally

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements-dev.txt
copy .env.example .env          # then edit the values (Linux/macOS: cp)
flask --app run init-db         # creates instance/gymshop.db with demo data
flask --app run run --debug     # http://127.0.0.1:5000
```

Demo accounts:

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@gymshop.test | Admin123! |
| Customer | client@gymshop.test | Client123! |

### Stripe payments (test mode)

1. Create a free account at https://dashboard.stripe.com and stay in **Test mode**.
2. Copy the secret key (`sk_test_...`) into `.env` as `STRIPE_SECRET_KEY`.
3. At checkout, choose **Online card** and pay with test card `4242 4242 4242 4242`, any future date and any CVC.

If `STRIPE_SECRET_KEY` is empty, only cash on delivery is offered.

## Security

| Rubric item | How it is done | Code |
|-------------|----------------|------|
| CSRF | Every form has a hidden random token kept in the session; POST requests without a valid token are rejected (400) | `security.py` |
| XSS | Jinja escapes every value shown in a page; Content-Security-Policy allows only scripts from this site | templates, `security.py` |
| SQL injection | All queries go through SQLAlchemy with bound parameters; no SQL is built from text | `repositories.py` |
| Uploads ≤ 12 MB | `MAX_CONTENT_LENGTH`; bigger requests get 413 | `config.py` |
| Allowed extensions | only jpg, jpeg, png, webp, and the content must be a real image (checked with Pillow) | `helpers.py`, `image_sanitizer.py` |
| Rate limiting | at most 100 requests per minute per IP, then 429 | `security.py` (`RateLimiter`) |
| CAPTCHA | image CAPTCHA on login and registration; the answer is stored only as an HMAC, expires in 5 minutes and works once | `services/captcha.py` |
| Steganography filtering | files with data after the end of the image are rejected; every image is redrawn as a new lossy WebP without metadata, which destroys data hidden in pixel bits or EXIF | `services/image_sanitizer.py` |
| Security headers (grade A) | Content-Security-Policy, Strict-Transport-Security, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy | `security.py` |
| `.htaccess` | hidden files, source code, database, logs and private folders get 403; only images can be opened from the uploads folder. Tested in CI on a real Apache server. On PythonAnywhere (no Apache) the same rules are applied in code by `block_suspicious_paths` | `.htaccess`, `static/uploads/.htaccess` |

Other measures:

- passwords stored as hashes
- cookies are `HttpOnly`, `SameSite=Lax` and `Secure` in production
- an order can be seen only by its owner or an admin
- payments are confirmed with Stripe, not by the browser
- attacks (CSRF, CAPTCHA failures, blocked paths, rate limit, rejected uploads) are written to the activity log

### Seeing the `.htaccess` rules at work

```bash
docker compose up --build       # the site behind Apache, on http://localhost:8080
curl -I http://localhost:8080/run.py                  # 403 Forbidden
curl -I http://localhost:8080/instance/gymshop.db     # 403 Forbidden
```

The whole project folder is public in this Apache setup, so only `.htaccess` protects the private files.

## Tests

```bash
python -m pytest -v
ruff check . && ruff format --check .
```

GitHub Actions (`.github/workflows/ci.yml`) has three jobs:

- **tests:** checks the code style with Ruff, then runs every test on Python 3.12 and 3.13.
- **smoke-test:** creates a real database, starts the site and checks that the main pages answer.
- **apache-and-seo:** starts the site behind Apache, checks that `.htaccess` blocks the private files and that the Lighthouse SEO score is at least 90.

## Deployment (PythonAnywhere, free)

1. Create a free **Beginner** account at https://www.pythonanywhere.com. Your username becomes the site address: `https://<user>.pythonanywhere.com`.
2. **Consoles** tab → **Bash**, then run:
   ```bash
   git clone https://github.com/craciunnicolas10/DAW-GymShop.git
   cd DAW-GymShop
   python3.13 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   python -c "import secrets; print(secrets.token_hex(32))"   # copy the printed value
   nano .env
   ```
3. In `.env`, set the values below, then save with `Ctrl+O`, `Enter` and exit with `Ctrl+X`:
   - `SECRET_KEY`: the printed value
   - `STRIPE_SECRET_KEY`: your Stripe test key
   - `BEHIND_PROXY=1`
   - `SESSION_COOKIE_SECURE=1`
4. Create the database: `flask --app run init-db`
5. **Web** tab → **Add a new web app** → **Next** → **Manual configuration** → **Python 3.13** → **Next**.
6. On the same Web page, set:
   - **Virtualenv**: `/home/<user>/DAW-GymShop/.venv`
   - **Static files**: URL `/static/`, directory `/home/<user>/DAW-GymShop/gymshop/static`
   - **Force HTTPS**: enabled
7. Click the **WSGI configuration file** link (`/var/www/<user>_pythonanywhere_com_wsgi.py`). Delete everything in it, write the code below, and save:
   ```python
   import sys

   sys.path.insert(0, "/home/<user>/DAW-GymShop")
   from run import app as application
   ```
8. Press the green **Reload** button and open `https://<user>.pythonanywhere.com`.

Notes:

- Updating the site later: in the Bash console run `cd DAW-GymShop && git pull`, then press **Reload**.
- Errors: the **Error log** link on the Web tab shows the Python errors.
- Free web apps expire after one month: before that, log in and extend the web app from the **Web** tab.
