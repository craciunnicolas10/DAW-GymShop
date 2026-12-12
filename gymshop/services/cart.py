"""Shopping cart kept in the session.

Only "product id -> quantity" pairs are stored; prices are always read from the database,
never trusted from the browser.
"""

from flask import session

MAX_QUANTITY_PER_PRODUCT = 20


class Cart:
    def __init__(self, storage):
        # The session is saved as JSON, where dictionary keys are always strings.
        self.items = storage

    def add(self, product_id, quantity=1, available_stock=None):
        """Add a product (or increase its quantity) and return the new quantity."""
        if quantity < 1:
            raise ValueError("Cantitatea trebuie să fie cel puțin 1.")

        limit = self._limit(available_stock)
        if limit < 1:
            raise ValueError("Produsul nu mai este în stoc.")

        new_quantity = min(self.get_quantity(product_id) + quantity, limit)
        self.items[str(product_id)] = new_quantity
        return new_quantity

    def update(self, product_id, quantity, available_stock=None):
        """Set the quantity of a product; 0 removes it."""
        limit = self._limit(available_stock)
        if quantity <= 0 or limit < 1:
            self.remove(product_id)
        else:
            self.items[str(product_id)] = min(quantity, limit)

    def remove(self, product_id):
        self.items.pop(str(product_id), None)

    def clear(self):
        self.items.clear()

    def get_quantity(self, product_id):
        return self.items.get(str(product_id), 0)

    def product_ids(self):
        return [int(product_id) for product_id in self.items]

    def total_quantity(self):
        return sum(self.items.values())

    def is_empty(self):
        return not self.items

    def lines(self, products_by_id):
        """Combine the cart with products loaded from the database.

        Products that no longer exist are removed from the cart.
        """
        result = []
        for product_id in self.product_ids():
            product = products_by_id.get(product_id)
            if product is None:
                self.remove(product_id)
                continue
            quantity = self.get_quantity(product_id)
            result.append({"product": product, "quantity": quantity, "subtotal": round(product.price * quantity, 2)})
        return result

    @staticmethod
    def total(lines):
        return round(sum(line["subtotal"] for line in lines), 2)

    @staticmethod
    def _limit(available_stock):
        if available_stock is None:
            return MAX_QUANTITY_PER_PRODUCT
        return min(MAX_QUANTITY_PER_PRODUCT, available_stock)


def get_cart():
    """The cart of the current visitor."""
    session.modified = True  # changes inside the dictionary must also be saved
    return Cart(session.setdefault("cart", {}))
