"""Online payments with Stripe Checkout (test mode).

The customer is sent to a payment page hosted by Stripe, so card data never touches our server.
After paying, Stripe sends the customer back and we ask Stripe whether the session was really paid.
"""

from abc import ABC, abstractmethod

import stripe

from ..exceptions import PaymentError


class PaymentGateway(ABC):
    """Interface for payment providers; another provider could be added without changing the controllers."""

    @abstractmethod
    def create_checkout(self, order, success_url, cancel_url):
        """Start a payment and return (session_id, payment_page_url)."""

    @abstractmethod
    def is_paid(self, session_id):
        """Return True when the payment was completed."""


class StripePaymentGateway(PaymentGateway):
    def __init__(self, secret_key, currency="ron"):
        self.secret_key = secret_key
        self.currency = currency

    def create_checkout(self, order, success_url, cancel_url):
        line_items = [
            {
                "price_data": {
                    "currency": self.currency,
                    "unit_amount": int(round(item.unit_price * 100)),  # Stripe needs the smallest unit: 89.99 -> 8999
                    "product_data": {"name": item.product.name},
                },
                "quantity": item.quantity,
            }
            for item in order.items
        ]

        try:
            session = stripe.checkout.Session.create(
                api_key=self.secret_key,
                mode="payment",
                line_items=line_items,
                customer_email=order.user.email,
                client_reference_id=str(order.id),
                metadata={"order_id": str(order.id)},
                success_url=success_url + "?session_id={CHECKOUT_SESSION_ID}",
                cancel_url=cancel_url,
            )
        except stripe.StripeError as error:
            raise PaymentError() from error

        return session.id, session.url

    def is_paid(self, session_id):
        try:
            session = stripe.checkout.Session.retrieve(session_id, api_key=self.secret_key)
        except stripe.StripeError as error:
            raise PaymentError() from error

        return session.payment_status == "paid"
