"""Unit tests for the Stripe gateway. Stripe itself is replaced, so no network call is made."""

from types import SimpleNamespace

import pytest
import stripe

from gymshop.exceptions import PaymentError
from gymshop.models import Order, OrderItem, Product, User
from gymshop.services.payment import PaymentGateway, StripePaymentGateway


@pytest.fixture
def order():
    order = Order(id=7, user=User(email="client@gymshop.test"))
    order.items = [OrderItem(product=Product(name="Creatine"), quantity=2, unit_price=89.99)]
    return order


def test_stripe_gateway_implements_the_interface():
    assert isinstance(StripePaymentGateway("sk_test"), PaymentGateway)


def test_create_checkout_sends_amounts_in_the_smallest_unit(monkeypatch, order):
    sent = {}

    def fake_create(**params):
        sent.update(params)
        return SimpleNamespace(id="cs_test_1", url="https://checkout.stripe.com/c/pay/cs_test_1")

    monkeypatch.setattr(stripe.checkout.Session, "create", fake_create)

    session_id, url = StripePaymentGateway("sk_test").create_checkout(order, "https://shop/ok", "https://shop/cancel")

    assert (session_id, url) == ("cs_test_1", "https://checkout.stripe.com/c/pay/cs_test_1")
    assert sent["line_items"][0]["price_data"]["unit_amount"] == 8999
    assert sent["line_items"][0]["price_data"]["currency"] == "ron"
    assert sent["line_items"][0]["quantity"] == 2
    assert sent["success_url"] == "https://shop/ok?session_id={CHECKOUT_SESSION_ID}"
    assert sent["metadata"] == {"order_id": "7"}


def test_is_paid_checks_the_payment_status(monkeypatch):
    monkeypatch.setattr(
        stripe.checkout.Session,
        "retrieve",
        lambda session_id, api_key: SimpleNamespace(payment_status="paid" if session_id == "cs_paid" else "unpaid"),
    )
    gateway = StripePaymentGateway("sk_test")

    assert gateway.is_paid("cs_paid")
    assert not gateway.is_paid("cs_other")


def test_stripe_errors_become_payment_errors(monkeypatch, order):
    def failing_create(**_params):
        raise stripe.APIConnectionError("network down")

    monkeypatch.setattr(stripe.checkout.Session, "create", failing_create)

    with pytest.raises(PaymentError):
        StripePaymentGateway("sk_test").create_checkout(order, "https://shop/ok", "https://shop/cancel")
