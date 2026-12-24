"""Product catalog: list with filters and product details."""

from flask import Blueprint, render_template, request

from ..exceptions import NotFoundError
from ..helpers import log_activity
from ..repositories import CategoryRepository, ProductRepository

products = Blueprint("products", __name__, url_prefix="/products")

SORT_LABELS = {
    "newest": "Newest",
    "price_asc": "Price: low to high",
    "price_desc": "Price: high to low",
    "name": "Name (A-Z)",
}


@products.route("/")
def index():
    category_slug = request.args.get("category", "").strip()
    search = request.args.get("search", "").strip()[:100]
    sort = request.args.get("sort", "newest")
    if sort not in SORT_LABELS:
        sort = "newest"

    category = None
    if category_slug:
        category = CategoryRepository().get_by_slug(category_slug)
        if category is None:
            raise NotFoundError("This category does not exist.")

    if search:
        log_activity("PRODUCT_SEARCH", search=search, category=category_slug or None)

    return render_template(
        "products/index.html",
        products=ProductRepository().search(category, search, sort),
        categories=CategoryRepository().get_all(),
        active_category=category,
        search=search,
        sort=sort,
        sort_labels=SORT_LABELS,
    )


@products.route("/<slug>")
def show(slug):
    repository = ProductRepository()
    product = repository.get_by_slug(slug)
    if product is None:
        raise NotFoundError("This product does not exist.")

    log_activity("PRODUCT_VIEW", product_id=product.id)

    return render_template("products/show.html", product=product, related_products=repository.get_related(product))
