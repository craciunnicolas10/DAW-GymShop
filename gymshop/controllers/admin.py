"""Administration area: dashboard, products, orders and the activity log. Only for the admin role."""

from pathlib import Path

from flask import Blueprint, current_app, flash, redirect, render_template, request, send_file, url_for
from sqlalchemy.exc import IntegrityError

from ..exceptions import ValidationError
from ..extensions import db
from ..helpers import admin_required, delete_product_image, log_activity, save_product_image, slugify
from ..models import Order, Product
from ..repositories import BrandRepository, CategoryRepository, OrderRepository, ProductRepository, UserRepository
from ..services.activity_logger import LEVELS, ActivityLogger
from ..validators import FormValidator

admin = Blueprint("admin", __name__, url_prefix="/admin")


@admin.route("/")
@admin_required
def dashboard():
    products, orders = ProductRepository(), OrderRepository()
    return render_template(
        "admin/dashboard.html",
        product_count=products.count(),
        low_stock_count=products.count_low_stock(),
        order_count=orders.count(),
        user_count=UserRepository().count(),
        revenue=orders.total_revenue(),
        recent_orders=orders.get_all()[:5],
    )


# ---------- Products ----------


@admin.route("/products")
@admin_required
def products():
    return render_template("admin/products.html", products=ProductRepository().get_all())


@admin.route("/products/new", methods=["GET", "POST"])
@admin_required
def create_product():
    if request.method == "GET":
        return render_product_form(None, {})

    form = request.form
    try:
        slug = validate_product(form)
        image_path = upload_image()
    except ValidationError as error:
        return render_product_form(None, form, error.errors, 422)

    product = Product(slug=slug, image_path=image_path)
    fill_product(product, form)
    ProductRepository().add(product)

    log_activity("ADMIN_PRODUCT_CREATE", product_id=product.id, name=product.name)
    flash(f"Produsul „{product.name}” a fost adăugat.", "success")
    return redirect(url_for("admin.products"))


@admin.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_product(product_id):
    repository = ProductRepository()
    product = repository.get_or_fail(product_id, "Produsul nu există.")

    if request.method == "GET":
        return render_product_form(product, product_to_form(product))

    form = request.form
    try:
        slug = validate_product(form, product.id)
        new_image_path = upload_image()
    except ValidationError as error:
        return render_product_form(product, form, error.errors, 422)

    if new_image_path:
        delete_product_image(product.image_path)
        product.image_path = new_image_path
    product.slug = slug
    fill_product(product, form)
    repository.save()

    log_activity("ADMIN_PRODUCT_UPDATE", product_id=product.id, price=product.price, stock=product.stock)
    flash(f"Produsul „{product.name}” a fost actualizat.", "success")
    return redirect(url_for("admin.products"))


@admin.route("/products/<int:product_id>/delete", methods=["POST"])
@admin_required
def delete_product(product_id):
    repository = ProductRepository()
    product = repository.get_or_fail(product_id, "Produsul nu există.")
    name, image_path = product.name, product.image_path

    try:
        repository.delete(product)
    except IntegrityError:
        # The product appears in orders (foreign key), so the database refuses to delete it.
        db.session.rollback()
        flash(f"Produsul „{name}” apare în comenzi și nu poate fi șters. Poți seta stocul la 0.", "error")
    else:
        delete_product_image(image_path)
        log_activity("ADMIN_PRODUCT_DELETE", product_id=product_id, name=name)
        flash(f"Produsul „{name}” a fost șters.", "success")

    return redirect(url_for("admin.products"))


def validate_product(form, product_id=None):
    """Validate the product form and return the URL slug generated from the name."""
    category_ids = [str(category.id) for category in CategoryRepository().get_all()]
    brand_ids = [str(brand.id) for brand in BrandRepository().get_all()]

    validator = (
        FormValidator(form)
        .required("name", "Nume")
        .min_length("name", "Nume", 3)
        .max_length("name", "Nume", 150)
        .required("category_id", "Categorie")
        .choice("category_id", "Categorie", category_ids)
        .required("brand_id", "Brand")
        .choice("brand_id", "Brand", brand_ids)
        .required("description", "Descriere")
        .min_length("description", "Descriere", 20)
        .max_length("description", "Descriere", 5000)
        .required("price", "Preț")
        .number("price", "Preț", 0.01)
        .required("stock", "Stoc")
        .integer("stock", "Stoc", 0, 100_000)
        .integer("weight_grams", "Gramaj", 1, 100_000)
        .integer("servings", "Porții", 1, 10_000)
    )

    slug = slugify(form.get("name", ""))
    if "name" not in validator.errors and (not slug or ProductRepository().slug_exists(slug, product_id)):
        validator.errors["name"] = "Există deja un produs cu un nume asemănător."

    validator.validate()
    return slug


def upload_image():
    file = request.files.get("image")
    if file is None or file.filename == "":
        return None
    return save_product_image(file)


def fill_product(product, form):
    product.name = form["name"].strip()
    product.category_id = int(form["category_id"])
    product.brand_id = int(form["brand_id"])
    product.description = form["description"].strip()
    product.price = round(float(form["price"]), 2)
    product.stock = int(form["stock"])
    product.weight_grams = int(form["weight_grams"]) if form.get("weight_grams") else None
    product.servings = int(form["servings"]) if form.get("servings") else None


def product_to_form(product):
    return {
        "name": product.name,
        "category_id": str(product.category_id),
        "brand_id": str(product.brand_id),
        "description": product.description,
        "price": f"{product.price:.2f}",
        "stock": str(product.stock),
        "weight_grams": str(product.weight_grams or ""),
        "servings": str(product.servings or ""),
    }


def render_product_form(product, form, errors=None, status=200):
    return render_template(
        "admin/product_form.html",
        product=product,
        form=form,
        errors=errors or {},
        categories=CategoryRepository().get_all(),
        brands=BrandRepository().get_all(),
        allowed_extensions=", ".join(sorted(current_app.config["ALLOWED_IMAGE_EXTENSIONS"])),
    ), status


# ---------- Orders ----------


@admin.route("/orders")
@admin_required
def orders():
    return render_template("admin/orders.html", orders=OrderRepository().get_all(), statuses=Order.STATUS_LABELS)


@admin.route("/orders/<int:order_id>/status", methods=["POST"])
@admin_required
def update_order_status(order_id):
    repository = OrderRepository()
    order = repository.get_or_fail(order_id, "Comanda nu există.")
    status = request.form.get("status", "")

    if status not in Order.STATUS_LABELS:
        flash("Statusul ales nu este valid.", "error")
        return redirect(url_for("admin.orders"))

    old_status = order.status
    repository.update_status(order, status)
    log_activity("ADMIN_ORDER_STATUS", order_id=order.id, old=old_status, new=status)
    flash(f"Statusul comenzii #{order.id} este acum „{order.status_label}”.", "success")
    return redirect(url_for("admin.orders"))


# ---------- Activity log ----------


@admin.route("/logs")
@admin_required
def logs():
    level = request.args.get("level", "").upper()
    if level not in LEVELS:
        level = ""
    search = request.args.get("search", "").strip()[:100]

    entries = ActivityLogger(current_app.config["ACTIVITY_LOG_FILE"]).read_entries(300, level, search)
    return render_template("admin/logs.html", entries=entries, levels=LEVELS, level=level, search=search)


@admin.route("/logs/download")
@admin_required
def download_logs():
    log_activity("ADMIN_LOG_DOWNLOAD")
    return send_file(
        Path(current_app.config["ACTIVITY_LOG_FILE"]).resolve(),
        mimetype="text/plain",
        as_attachment=True,
        download_name="activity.log",
    )
