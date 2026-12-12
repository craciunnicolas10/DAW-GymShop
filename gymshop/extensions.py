"""Flask extensions, created here once and connected to the app in create_app()."""

import sqlite3

from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine

db = SQLAlchemy()

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Te rugăm să te autentifici pentru a continua."
login_manager.login_message_category = "info"
login_manager.session_protection = "strong"  # the login is dropped if the session is used from another browser


@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(connection, _record):
    """SQLite ignores foreign keys unless they are switched on for every connection."""
    if isinstance(connection, sqlite3.Connection):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.close()
