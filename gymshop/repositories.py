"""Repositories: the only place where the database is queried.

Controllers ask a repository for data ("give me the featured products") and never write queries themselves.
SQLAlchemy always sends the values separately from the SQL text, so user input can not change a query.
"""

from abc import ABC, abstractmethod

from sqlalchemy import func, or_

from .exceptions import NotFoundError, ValidationError
from .extensions import db
from .models import Brand, Category, Order, OrderItem, Product, Role, User


class RepositoryInterface(ABC):
    """Interface (abstract class) that every repository implements."""

    @abstractmethod
    def get_all(self):
        """Return all records."""

    @abstractmethod
    def get_by_id(self, record_id):
        """Return one record or None."""

    @abstractmethod
    def add(self, record):
        """Save a new record."""

    @abstractmethod
    def delete(self, record):
        """Delete a record."""


class BaseRepository(RepositoryInterface):
    """Common implementation; child classes only set `model`."""

    model = None

    def get_all(self):
        return self.model.query.order_by(self.model.id).all()

    def get_by_id(self, record_id):
        return db.session.get(self.model, record_id)

    def get_or_fail(self, record_id, message=None):
        record = self.get_by_id(record_id)
        if record is None:
            raise NotFoundError(message)
        return record

    def add(self, record):
        db.session.add(record)
        db.session.commit()
        return record

    def delete(self, record):
        db.session.delete(record)
        db.session.commit()

    def save(self):
        db.session.commit()

    def count(self):
        return self.model.query.count()


class CategoryRepository(BaseRepository):
    model = Category

    def get_all(self):
        return Category.query.order_by(Category.name).all()

    def get_by_slug(self, slug):
        return Category.query.filter_by(slug=slug).first()


class BrandRepository(BaseRepository):
    model = Brand

    def get_all(self):
        return Brand.query.order_by(Brand.name).all()


class ProductRepository(BaseRepository):
    model = Product

    SORT_OPTIONS = {
        "newest": (Product.created_at.desc(), Product.id.desc()),
        "price_asc": (Product.price.asc(),),
        "price_desc": (Product.price.desc(),),
        "name": (Product.name.asc(),),
    }

    def get_all(self):
        return Product.query.order_by(Product.id.desc()).all()

    def get_by_slug(self, slug):
        return Product.query.filter_by(slug=slug).first()

    def search(self, category=None, text="", sort="newest"):
        """Catalog list filtered by category and searched by product or brand name."""
        query = Product.query.join(Brand)

        if category is not None:
            query = query.filter(Product.category_id == category.id)

        if text:
            pattern = f"%{text}%"
            query = query.filter(or_(Product.name.ilike(pattern), Brand.name.ilike(pattern)))

        order = self.SORT_OPTIONS.get(sort, self.SORT_OPTIONS["newest"])
        return query.order_by(*order).all()

    def get_featured(self, limit=8):
        return Product.query.filter(Product.stock > 0).order_by(Product.id).limit(limit).all()

    def get_related(self, product, limit=4):
        return (
            Product.query.filter(Product.category_id == product.category_id, Product.id != product.id)
            .limit(limit)
            .all()
        )

    def get_by_ids(self, product_ids):
        """Return {product_id: product} for the shopping cart."""
        if not product_ids:
            return {}
        products = Product.query.filter(Product.id.in_(product_ids)).all()
        return {product.id: product for product in products}

    def slug_exists(self, slug, except_id=None):
        query = Product.query.filter(Product.slug == slug)
        if except_id is not None:
            query = query.filter(Product.id != except_id)
        return query.first() is not None

    def count_low_stock(self):
        return Product.query.filter(Product.stock <= Product.LOW_STOCK_LIMIT).count()


class UserRepository(BaseRepository):
    model = User

    def get_by_email(self, email):
        return User.query.filter(func.lower(User.email) == email.strip().lower()).first()

    def email_exists(self, email):
        return self.get_by_email(email) is not None

    def create_customer(self, full_name, email, password):
        role = Role.query.filter_by(name=Role.CUSTOMER).one()
        user = User(full_name=full_name, email=email.strip().lower(), role=role)
        user.set_password(password)
        return self.add(user)


class OrderRepository(BaseRepository):
    model = Order

    def get_all(self):
        return Order.query.order_by(Order.created_at.desc(), Order.id.desc()).all()

    def get_for_user(self, user):
        return Order.query.filter_by(user_id=user.id).order_by(Order.created_at.desc(), Order.id.desc()).all()

    def create_order(self, user, shipping_address, phone, payment_method, cart_lines):
        """Save the order and decrease the stock in one transaction.

        If a product no longer has enough stock, nothing is saved.
        """
        order = Order(
            user=user,
            shipping_address=shipping_address,
            phone=phone,
            payment_method=payment_method,
            status="pending",
        )

        for line in cart_lines:
            product = line["product"]
            if product.stock < line["quantity"]:
                db.session.rollback()
                raise ValidationError({"stock": f"Stoc insuficient pentru produsul „{product.name}”."})

            product.stock -= line["quantity"]
            order.items.append(OrderItem(product=product, quantity=line["quantity"], unit_price=product.price))

        db.session.add(order)
        db.session.commit()
        return order

    def update_status(self, order, status):
        order.status = status
        db.session.commit()

    def total_revenue(self):
        total = (
            db.session.query(func.sum(OrderItem.quantity * OrderItem.unit_price))
            .join(Order)
            .filter(Order.status != "cancelled")
            .scalar()
        )
        return round(total or 0, 2)
