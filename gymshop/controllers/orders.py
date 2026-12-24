"""Checkout, online payment and order history. Every page requires a logged in user."""

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..exceptions import ForbiddenError, PaymentError, ValidationError
from ..helpers import log_activity
from ..models import Order
from ..repositories import OrderRepository, ProductRepository
from ..services.activity_logger import WARNING
from ..services.cart import Cart, get_cart
from ..validators import FormValidator

orders = Blueprint("orders", __name__)


def payment_gateway():
    """The Stripe gateway, or None when no Stripe key is configured."""
    return current_app.extensions.get("payment_gateway")


def cart_lines():
    shopping_cart = get_cart()
    return shopping_cart.lines(ProductRepository().get_by_ids(shopping_cart.product_ids()))


def allowed_payment_methods():
    """Card payments are offered only when Stripe is configured."""
    if payment_gateway() is None:
        return [Order.PAYMENT_CASH]
    return [Order.PAYMENT_CARD, Order.PAYMENT_CASH]


def validate_checkout(form):
    (
        FormValidator(form)
        .required("shipping_address", "Adresă de livrare")
        .min_length("shipping_address", "Adresă de livrare", 10)
        .max_length("shipping_address", "Adresă de livrare", 255)
        .required("phone", "Telefon")
        .pattern("phone", r"(\+4)?07\d{8}", "Introdu un număr de telefon mobil valid (ex. 0712345678).")
        .required("payment_method", "Metodă de plată")
        .choice("payment_method", "Metodă de plată", allowed_payment_methods())
        .validate()
    )


def render_checkout(lines, errors=None, form=None, status=200):
    payment_methods = allowed_payment_methods()
    page = render_template(
        "orders/checkout.html",
        lines=lines,
        total=Cart.total(lines),
        errors=errors or {},
        form=form or {"payment_method": payment_methods[0]},
        payment_methods=payment_methods,
    )
    return page, status


def find_own_order(order_id):
    """Authorization: a customer sees only his own orders, the admin sees all of them."""
    order = OrderRepository().get_or_fail(order_id, "Comanda nu există.")
    if not order.belongs_to(current_user) and not current_user.is_admin:
        log_activity("ACCESS_DENIED", level=WARNING, order_id=order_id)
        raise ForbiddenError("Nu ai acces la această comandă.")
    return order


def start_card_payment(order):
    """Create a Stripe payment page for the order and send the customer there."""
    session_id, payment_url = payment_gateway().create_checkout(
        order,
        success_url=url_for("orders.payment_success", order_id=order.id, _external=True),
        cancel_url=url_for("orders.payment_cancel", order_id=order.id, _external=True),
    )
    order.stripe_session_id = session_id
    OrderRepository().save()
    log_activity("PAYMENT_STARTED", order_id=order.id)
    return redirect(payment_url, code=303)


@orders.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    lines = cart_lines()
    if not lines:
        flash("Coșul este gol. Adaugă produse înainte de a finaliza comanda.", "info")
        return redirect(url_for("cart.index"))

    if request.method == "GET":
        return render_checkout(lines)

    form = request.form
    try:
        validate_checkout(form)
        order = OrderRepository().create_order(
            current_user, form["shipping_address"].strip(), form["phone"].strip(), form["payment_method"], lines
        )
    except ValidationError as error:
        if "stock" in error.errors:
            flash(error.errors["stock"], "error")
            return redirect(url_for("cart.index"))
        return render_checkout(lines, error.errors, form, 422)

    get_cart().clear()
    log_activity("ORDER_PLACED", order_id=order.id, total=order.total, payment=order.payment_method)

    if order.payment_method == Order.PAYMENT_CARD:
        try:
            return start_card_payment(order)
        except PaymentError as error:
            flash(f"Comanda #{order.id} a fost salvată, dar plata nu a putut fi pornită: {error.message}", "error")
            return redirect(url_for("orders.show", order_id=order.id))

    flash(f"Comanda #{order.id} a fost plasată cu succes. Îți mulțumim!", "success")
    return redirect(url_for("orders.show", order_id=order.id))


@orders.route("/orders/<int:order_id>/pay", methods=["POST"])
@login_required
def pay(order_id):
    """Retry the card payment for an order that is still unpaid."""
    order = find_own_order(order_id)
    if not order.awaits_card_payment or payment_gateway() is None:
        flash("Această comandă nu mai poate fi plătită online.", "error")
        return redirect(url_for("orders.show", order_id=order.id))
    return start_card_payment(order)


@orders.route("/orders/<int:order_id>/payment/success")
@login_required
def payment_success(order_id):
    order = find_own_order(order_id)
    session_id = request.args.get("session_id", "")

    # The status is checked with Stripe: a visitor can not mark an order as paid by opening this URL.
    if order.awaits_card_payment and session_id == order.stripe_session_id and payment_gateway().is_paid(session_id):
        OrderRepository().update_status(order, "paid")
        log_activity("PAYMENT_SUCCESS", order_id=order.id, total=order.total)
        flash(f"Plata pentru comanda #{order.id} a fost confirmată. Îți mulțumim!", "success")
    elif order.status != "paid":
        log_activity("PAYMENT_NOT_CONFIRMED", level=WARNING, order_id=order.id)
        flash("Plata nu a fost confirmată încă.", "error")

    return redirect(url_for("orders.show", order_id=order.id))


@orders.route("/orders/<int:order_id>/payment/cancel")
@login_required
def payment_cancel(order_id):
    order = find_own_order(order_id)
    log_activity("PAYMENT_CANCELLED", level=WARNING, order_id=order.id)
    flash("Plata a fost anulată. Poți încerca din nou din pagina comenzii.", "info")
    return redirect(url_for("orders.show", order_id=order.id))


@orders.route("/orders")
@login_required
def index():
    return render_template("orders/index.html", orders=OrderRepository().get_for_user(current_user))


@orders.route("/orders/<int:order_id>")
@login_required
def show(order_id):
    return render_template(
        "orders/show.html", order=find_own_order(order_id), card_enabled=payment_gateway() is not None
    )
