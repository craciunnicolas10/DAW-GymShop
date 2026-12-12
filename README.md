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
- Activity log: user actions are written to `logs/activity.log`. You can read, filter and download it from **Admin → Jurnal activitate**.
- SEO:
  - title, description, canonical and Open Graph tags on every page
  - JSON-LD data for products
  - `robots.txt` and `sitemap.xml`
- Responsive layout for desktop, tablet and phone
- 61 automated tests (pytest) run by GitHub Actions on every push

## Tech stack

| Part | Technology |
|------|------------|
| Backend | Python 3.12+, Flask 3, Flask-Login |
| Database | SQLite through Flask-SQLAlchemy (any SQL database works via `DATABASE_URL`) |
| Payments | Stripe Checkout (official `stripe` library) |
| Frontend | Jinja templates, plain CSS (4 files) and plain JavaScript |
| Tests / CI | pytest, GitHub Actions |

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
  seed.py              demo data
  services/
    cart.py            Cart (shopping cart in the session)
    activity_logger.py ActivityLogger (writes and reads the log file)
    payment.py         PaymentGateway interface and StripePaymentGateway
  controllers/         one Blueprint per area: main, products, auth, cart, orders, admin
  templates/           Jinja pages (views)
  static/              css, js, images, uploads
tests/                 pytest tests
run.py                 entry point (exports `app`)
```

How a request flows: **URL → controller (Blueprint) → repository → model / database → template (view)**.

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
3. At checkout, choose **Card online** and pay with test card `4242 4242 4242 4242`, any future date and any CVC.

If `STRIPE_SECRET_KEY` is empty, only cash on delivery is offered.

## Tests

```bash
python -m pytest -v
```

GitHub Actions (`.github/workflows/ci.yml`) has two jobs:

- **tests:** runs every test on Python 3.12 and 3.13.
- **smoke-test:** creates a real database, starts the site and checks that the main pages answer.

## Deployment (PythonAnywhere, free)

1. Create an account at https://www.pythonanywhere.com and open a **Bash console**.
2. `git clone https://github.com/craciunnicolas10/DAW-GymShop.git && cd DAW-GymShop`
3. `python3.13 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
4. Create `.env` with a long random `SECRET_KEY` and your `STRIPE_SECRET_KEY`.
5. Run `flask --app run init-db`.
6. **Web** tab → *Add a new web app* → *Manual configuration* (Python 3.13). Then set:
   - **Virtualenv**: `/home/<user>/DAW-GymShop/.venv`
   - **Static files**: URL `/static/` → `/home/<user>/DAW-GymShop/gymshop/static`
   - **WSGI file**: replace its content with:
     ```python
     import sys
     sys.path.insert(0, "/home/<user>/DAW-GymShop")
     from run import app as application
     ```
7. Press **Reload**. The site is live at `https://<user>.pythonanywhere.com`.

To update the site later, run `git pull` in the console and press **Reload**.
