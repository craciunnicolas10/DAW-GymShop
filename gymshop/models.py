"""Database models (the "M" in MVC). Every class is one table.

The schema is in the third normal form: roles, categories and brands have their own tables
and are referenced by foreign keys, and the order total is calculated, never stored.
"""

from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def format_price(amount):
    """89.99 -> '89,99 lei' (Romanian number format)."""
    formatted = f"{amount:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return f"{formatted} lei"


class BaseModel(db.Model):
    """Parent class of all models: every table has an integer primary key named id."""

    __abstract__ = True

    id = db.Column(db.Integer, primary_key=True)


class Role(BaseModel):
    __tablename__ = "roles"

    ADMIN = "admin"
    CUSTOMER = "customer"

    name = db.Column(db.String(30), unique=True, nullable=False)


class User(BaseModel, UserMixin):
    __tablename__ = "users"

    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    role = db.relationship("Role")
    orders = db.relationship("Order", back_populates="user")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role is not None and self.role.name == Role.ADMIN


class Category(BaseModel):
    __tablename__ = "categories"

    name = db.Column(db.String(80), unique=True, nullable=False)
    slug = db.Column(db.String(80), unique=True, nullable=False)
    description = db.Column(db.String(255), nullable=False, default="")

    products = db.relationship("Product", back_populates="category")


class Brand(BaseModel):
    __tablename__ = "brands"

    name = db.Column(db.String(80), unique=True, nullable=False)
    country = db.Column(db.String(60), nullable=False)

    products = db.relationship("Product", back_populates="brand")


class Product(BaseModel):
    __tablename__ = "products"

    LOW_STOCK_LIMIT = 5
    PLACEHOLDER_IMAGE = "images/products/placeholder.svg"

    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    brand_id = db.Column(db.Integer, db.ForeignKey("brands.id"), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    slug = db.Column(db.String(160), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Numeric(10, 2, asdecimal=False), nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)
    weight_grams = db.Column(db.Integer)
    servings = db.Column(db.Integer)
    image_path = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    category = db.relationship("Category", back_populates="products")
    brand = db.relationship("Brand", back_populates="products")

    @property
    def is_in_stock(self):
        return self.stock > 0

    @property
    def is_low_stock(self):
        return 0 < self.stock <= self.LOW_STOCK_LIMIT

    @property
    def formatted_price(self):
        return format_price(self.price)

    @property
    def price_per_serving(self):
        """Useful for comparing products of different sizes."""
        if not self.servings:
            return None
        return round(self.price / self.servings, 2)

    @property
    def image(self):
        """Path of the image inside the static folder."""
        return self.image_path or self.PLACEHOLDER_IMAGE


class Order(BaseModel):
    __tablename__ = "orders"

    STATUS_LABELS = {
        "pending": "În așteptare",
        "paid": "Plătită",
        "processing": "În procesare",
        "shipped": "Expediată",
        "delivered": "Livrată",
        "cancelled": "Anulată",
    }
    PAYMENT_CASH = "cash"
    PAYMENT_CARD = "card"
    PAYMENT_LABELS = {PAYMENT_CASH: "Ramburs la livrare", PAYMENT_CARD: "Card online (Stripe)"}

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending")
    payment_method = db.Column(db.String(10), nullable=False, default=PAYMENT_CASH)
    stripe_session_id = db.Column(db.String(255))
    shipping_address = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    user = db.relationship("User", back_populates="orders")
    items = db.relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")

    @property
    def total(self):
        return round(sum(item.subtotal for item in self.items), 2)

    @property
    def status_label(self):
        return self.STATUS_LABELS.get(self.status, self.status)

    @property
    def payment_label(self):
        return self.PAYMENT_LABELS.get(self.payment_method, self.payment_method)

    @property
    def awaits_card_payment(self):
        return self.payment_method == self.PAYMENT_CARD and self.status == "pending"

    def belongs_to(self, user):
        return self.user_id == user.id


class OrderItem(db.Model):
    """One line of an order. The primary key is (order_id, product_id).

    unit_price is the price at the moment of the order, so it depends on the whole key.
    """

    __tablename__ = "order_items"

    order_id = db.Column(db.Integer, db.ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), primary_key=True)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(10, 2, asdecimal=False), nullable=False)

    order = db.relationship("Order", back_populates="items")
    product = db.relationship("Product")

    @property
    def subtotal(self):
        return round(self.unit_price * self.quantity, 2)
