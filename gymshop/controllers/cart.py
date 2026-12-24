"""Shopping cart pages."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..helpers import log_activity
from ..repositories import ProductRepository
from ..services.cart import Cart, get_cart

cart = Blueprint("cart", __name__, url_prefix="/cart")


def read_int(field, default=0):
    try:
        return int(request.form.get(field, default))
    except ValueError:
        return default


@cart.route("/")
def index():
    shopping_cart = get_cart()
    lines = shopping_cart.lines(ProductRepository().get_by_ids(shopping_cart.product_ids()))
    return render_template("cart/index.html", lines=lines, total=Cart.total(lines))


@cart.route("/add", methods=["POST"])
def add():
    product = ProductRepository().get_or_fail(read_int("product_id"), "This product does not exist.")
    quantity = read_int("quantity", 1)

    try:
        new_quantity = get_cart().add(product.id, quantity, product.stock)
    except ValueError as error:
        flash(str(error), "error")
    else:
        log_activity("CART_ADD", product_id=product.id, quantity=quantity, cart_quantity=new_quantity)
        flash(f"'{product.name}' was added to your cart.", "success")

    return redirect(url_for("cart.index"))


@cart.route("/update", methods=["POST"])
def update():
    product_id = read_int("product_id")
    product = ProductRepository().get_by_id(product_id)
    shopping_cart = get_cart()

    if product is None:
        shopping_cart.remove(product_id)
    else:
        shopping_cart.update(product_id, read_int("quantity"), product.stock)

    log_activity("CART_UPDATE", product_id=product_id, quantity=shopping_cart.get_quantity(product_id))
    flash("Your cart was updated.", "success")
    return redirect(url_for("cart.index"))


@cart.route("/remove", methods=["POST"])
def remove():
    product_id = read_int("product_id")
    get_cart().remove(product_id)
    log_activity("CART_REMOVE", product_id=product_id)
    flash("The product was removed from your cart.", "success")
    return redirect(url_for("cart.index"))
