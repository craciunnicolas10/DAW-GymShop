"""GymShop - online store for gym supplements, built with Flask.

create_app() builds the application: settings, database, login, controllers and error pages.
"""

from datetime import datetime
from pathlib import Path

import click
from flask import Flask, render_template, request
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import Config
from .exceptions import AppError
from .extensions import db, login_manager
from .helpers import log_activity
from .models import User, format_price
from .security import register_security
from .services.activity_logger import ERROR, WARNING
from .services.cart import get_cart
from .services.payment import StripePaymentGateway


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)  # folder of the SQLite database

    if app.config["BEHIND_PROXY"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)  # build https:// links behind the proxy

    db.init_app(app)
    login_manager.init_app(app)

    secret_key = app.config["STRIPE_SECRET_KEY"]
    app.extensions["payment_gateway"] = StripePaymentGateway(secret_key, app.config["CURRENCY"]) if secret_key else None

    register_security(app)
    register_controllers(app)
    register_template_helpers(app)
    register_error_handlers(app)
    register_commands(app)

    return app


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def register_controllers(app):
    from .controllers.admin import admin
    from .controllers.auth import auth
    from .controllers.cart import cart
    from .controllers.main import main
    from .controllers.orders import orders
    from .controllers.products import products

    for blueprint in (main, products, auth, cart, orders, admin):
        app.register_blueprint(blueprint)


def register_template_helpers(app):
    app.add_template_filter(format_price, "price")

    @app.context_processor
    def layout_data():
        """Values available in every template (used by the header and footer)."""
        return {"cart_count": get_cart().total_quantity(), "current_year": datetime.now().year}


def register_error_handlers(app):
    def render_error(status_code, message, **details):
        """Write the error in the activity log and show the error page."""
        level = ERROR if status_code >= 500 else WARNING
        log_activity(f"HTTP_{status_code}", level=level, method=request.method, path=request.path, **details)
        return render_template("errors/error.html", status_code=status_code, message=message), status_code

    @app.errorhandler(AppError)
    def handle_app_error(error):
        return render_error(error.status_code, error.message)

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        messages = {
            404: "Pagina căutată nu există.",
            405: "Metoda folosită nu este permisă pentru această pagină.",
            413: "Fișierul trimis este prea mare (maximum 12 MB).",
        }
        return render_error(error.code, messages.get(error.code, error.description))

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        if app.testing:
            raise error
        db.session.rollback()
        message = "A apărut o eroare neașteptată. Te rugăm să încerci din nou."
        return render_error(500, message, error=f"{type(error).__name__}: {error}")


def register_commands(app):
    @app.cli.command("init-db")
    def init_db_command():
        """Create the tables and add the demo data (deletes existing data)."""
        from .seed import seed_database

        db.drop_all()
        db.create_all()
        seed_database()
        click.echo("Database created with demo data.")
