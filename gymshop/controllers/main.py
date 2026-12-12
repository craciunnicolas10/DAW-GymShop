"""Home page, static pages and the SEO files (robots.txt, sitemap.xml)."""

from flask import Blueprint, Response, render_template, url_for

from ..repositories import CategoryRepository, ProductRepository

main = Blueprint("main", __name__)


@main.route("/")
def home():
    return render_template(
        "home/index.html",
        categories=CategoryRepository().get_all(),
        featured_products=ProductRepository().get_featured(8),
    )


@main.route("/about")
def about():
    return render_template("pages/about.html")


@main.route("/robots.txt")
def robots():
    lines = [
        "User-agent: *",
        "Disallow: /admin",
        "Disallow: /cart",
        "Disallow: /checkout",
        "Disallow: /orders",
        "Allow: /",
        f"Sitemap: {url_for('main.sitemap', _external=True)}",
    ]
    return Response("\n".join(lines) + "\n", mimetype="text/plain")


@main.route("/sitemap.xml")
def sitemap():
    """List of public pages for search engines."""
    pages = [
        url_for("main.home", _external=True),
        url_for("products.index", _external=True),
        url_for("main.about", _external=True),
    ]
    pages += [url_for("products.index", category=c.slug, _external=True) for c in CategoryRepository().get_all()]
    pages += [url_for("products.show", slug=p.slug, _external=True) for p in ProductRepository().get_all()]

    xml = render_template("sitemap.xml", pages=pages)
    return Response(xml, mimetype="application/xml")
