"""Shared test setup: a fresh in-memory database with the demo data for every test."""

import pytest

from gymshop import create_app
from gymshop.config import TestConfig
from gymshop.extensions import db
from gymshop.seed import seed_database
from gymshop.services.payment import PaymentGateway


class FakePaymentGateway(PaymentGateway):
    """Replaces Stripe in tests, so no real network call is made."""

    def __init__(self):
        self.paid_sessions = set()

    def create_checkout(self, order, success_url, cancel_url):
        return f"cs_test_{order.id}", f"https://checkout.stripe.test/pay/cs_test_{order.id}"

    def is_paid(self, session_id):
        return session_id in self.paid_sessions


@pytest.fixture
def app(tmp_path):
    TestConfig.ACTIVITY_LOG_FILE = str(tmp_path / "activity.log")
    TestConfig.UPLOAD_FOLDER = tmp_path / "uploads"
    app = create_app(TestConfig)
    app.extensions["payment_gateway"] = FakePaymentGateway()

    with app.app_context():
        db.create_all()
        seed_database()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def login(client):
    def do_login(email="client@gymshop.test", password="Client123!"):
        return client.post("/login", data={"email": email, "password": password})

    return do_login


@pytest.fixture
def read_log(app):
    def read():
        with open(app.config["ACTIVITY_LOG_FILE"], encoding="utf-8") as log_file:
            return log_file.read()

    return read
