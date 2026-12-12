"""Functional tests: cart, checkout with cash on delivery and with card (Stripe replaced by a fake gateway)."""

from gymshop.extensions import db
from gymshop.models import Order, Product

ADDRESS = {"shipping_address": "Str. Testului nr. 1, București", "phone": "0712345678"}


def add_to_cart(client, product_id=1, quantity=2):
    return client.post("/cart/add", data={"product_id": product_id, "quantity": quantity})


def test_add_update_and_remove_cart_products(client, read_log):
    add_to_cart(client)
    assert "Creatină Monohidrat 300g" in client.get("/cart/").get_data(as_text=True)

    client.post("/cart/update", data={"product_id": 1, "quantity": 5})
    with client.session_transaction() as session:
        assert session["cart"] == {"1": 5}

    client.post("/cart/remove", data={"product_id": 1})
    assert "Coșul tău este gol" in client.get("/cart/").get_data(as_text=True)
    assert "| CART_ADD |" in read_log()


def test_product_out_of_stock_can_not_be_added(client):
    product = Product.query.filter_by(slug="pump-fara-stimulente").one()  # seeded with stock 0
    response = client.post("/cart/add", data={"product_id": product.id, "quantity": 1}, follow_redirects=True)
    assert "nu mai este în stoc" in response.get_data(as_text=True)


def test_checkout_requires_login(client):
    add_to_cart(client)
    assert "/login" in client.get("/checkout").headers["Location"]


def test_invalid_checkout_data_shows_errors(client, login):
    login()
    add_to_cart(client)
    response = client.post("/checkout", data={"shipping_address": "scurt", "phone": "123", "payment_method": "cash"})
    assert response.status_code == 422


def test_cash_order_decreases_stock_and_empties_cart(client, login, read_log):
    login()
    add_to_cart(client, product_id=1, quantity=2)

    response = client.post("/checkout", data={**ADDRESS, "payment_method": "cash"})

    order = db.session.query(Order).order_by(Order.id.desc()).first()
    assert response.headers["Location"].endswith(f"/orders/{order.id}")
    assert order.total == 179.98
    assert order.status == "pending"
    assert db.session.get(Product, 1).stock == 48
    with client.session_transaction() as session:
        assert session["cart"] == {}
    assert "| ORDER_PLACED |" in read_log()


def test_card_order_redirects_to_stripe_and_is_marked_paid(app, client, login, read_log):
    login()
    add_to_cart(client, product_id=4, quantity=1)

    response = client.post("/checkout", data={**ADDRESS, "payment_method": "card"})

    order = db.session.query(Order).order_by(Order.id.desc()).first()
    assert response.status_code == 303
    assert response.headers["Location"] == f"https://checkout.stripe.test/pay/cs_test_{order.id}"
    assert order.stripe_session_id == f"cs_test_{order.id}"

    # A visitor can not mark the order as paid without a real payment.
    client.get(f"/orders/{order.id}/payment/success?session_id=cs_test_{order.id}")
    assert db.session.get(Order, order.id).status == "pending"

    # After Stripe confirms the payment, the order becomes "paid".
    app.extensions["payment_gateway"].paid_sessions.add(f"cs_test_{order.id}")
    client.get(f"/orders/{order.id}/payment/success?session_id=cs_test_{order.id}")
    assert db.session.get(Order, order.id).status == "paid"
    assert "| PAYMENT_SUCCESS |" in read_log()


def test_order_history_lists_own_orders(client, login):
    login()
    page = client.get("/orders").get_data(as_text=True)
    assert "Vezi comanda #1" in page
