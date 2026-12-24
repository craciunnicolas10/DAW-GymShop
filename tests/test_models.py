"""Unit tests for the models (no database needed)."""

import pytest

from gymshop.models import Order, OrderItem, Product, Role, User, format_price


def test_format_price_adds_separators_and_currency():
    assert format_price(1234.5) == "1,234.50 RON"
    assert format_price(89.99) == "89.99 RON"


def test_product_stock_status():
    assert Product(stock=50).is_in_stock
    assert not Product(stock=50).is_low_stock
    assert Product(stock=3).is_low_stock
    assert not Product(stock=0).is_in_stock


def test_product_price_per_serving_and_image():
    product = Product(price=89.99, servings=60)
    assert product.price_per_serving == 1.5
    assert Product(price=10).price_per_serving is None
    assert product.image == Product.PLACEHOLDER_IMAGE


def test_order_total_is_calculated_from_items():
    order = Order(status="pending")
    order.items = [OrderItem(quantity=2, unit_price=89.99), OrderItem(quantity=1, unit_price=219.99)]
    assert order.total == pytest.approx(399.97)
    assert order.status_label == "Pending"


def test_user_password_is_hashed_and_checked():
    user = User(email="client@gymshop.test", role=Role(name=Role.CUSTOMER))
    user.set_password("Client123!")

    assert user.password_hash != "Client123!"
    assert user.check_password("Client123!")
    assert not user.check_password("wrong")
    assert not user.is_admin
