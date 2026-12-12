"""Unit tests for the shopping cart."""

import pytest

from gymshop.models import Product
from gymshop.services.cart import MAX_QUANTITY_PER_PRODUCT, Cart


@pytest.fixture
def cart():
    return Cart({})


def test_add_new_product_stores_quantity(cart):
    assert cart.add(5, 2) == 2
    assert cart.items == {"5": 2}


def test_add_existing_product_increases_quantity(cart):
    cart.add(5, 1)
    cart.add(5, 3)
    assert cart.get_quantity(5) == 4


def test_add_is_limited_by_stock_and_maximum(cart):
    assert cart.add(1, 10, available_stock=3) == 3
    assert cart.add(2, 50) == MAX_QUANTITY_PER_PRODUCT


def test_add_rejects_invalid_quantity(cart):
    with pytest.raises(ValueError):
        cart.add(5, 0)


def test_add_rejects_product_out_of_stock(cart):
    with pytest.raises(ValueError):
        cart.add(5, 1, available_stock=0)


def test_update_to_zero_removes_product(cart):
    cart.add(5, 2)
    cart.update(5, 0)
    assert cart.is_empty()


def test_lines_and_total_use_database_prices(cart):
    cart.add(1, 2)
    cart.add(2, 1)
    cart.add(99, 1)  # this product does not exist any more
    products = {1: Product(id=1, name="Creatină", price=89.99), 2: Product(id=2, name="Whey", price=219.99)}

    lines = cart.lines(products)

    assert len(lines) == 2
    assert Cart.total(lines) == pytest.approx(399.97)
    assert cart.get_quantity(99) == 0
    assert cart.total_quantity() == 3


def test_clear_empties_the_cart(cart):
    cart.add(1, 2)
    cart.clear()
    assert cart.items == {}
