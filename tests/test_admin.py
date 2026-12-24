"""Functional tests for the administration area."""

import io

from gymshop.extensions import db
from gymshop.models import Order, Product

NEW_PRODUCT = {
    "name": "Creatine Test 250g",
    "category_id": "1",
    "brand_id": "1",
    "description": "Product created automatically by the tests.",
    "price": "49.90",
    "stock": "5",
}


def test_admin_pages_open(client, login):
    login("admin@gymshop.test", "Admin123!")
    for path in [
        "/admin/",
        "/admin/products",
        "/admin/products/new",
        "/admin/products/1/edit",
        "/admin/orders",
        "/admin/logs",
    ]:
        assert client.get(path).status_code == 200, path


def test_admin_creates_edits_and_deletes_product(client, login, read_log):
    login("admin@gymshop.test", "Admin123!")

    client.post("/admin/products/new", data=NEW_PRODUCT)
    product = Product.query.filter_by(slug="creatine-test-250g").one()
    assert client.get("/products/creatine-test-250g").status_code == 200

    client.post(f"/admin/products/{product.id}/edit", data={**NEW_PRODUCT, "price": "39.90", "stock": "12"})
    assert (db.session.get(Product, product.id).price, db.session.get(Product, product.id).stock) == (39.90, 12)

    client.post(f"/admin/products/{product.id}/delete")
    assert db.session.get(Product, product.id) is None

    log = read_log()
    assert "| ADMIN_PRODUCT_CREATE |" in log and "| ADMIN_PRODUCT_DELETE |" in log


def test_invalid_product_form_shows_errors(client, login):
    login("admin@gymshop.test", "Admin123!")
    response = client.post("/admin/products/new", data={**NEW_PRODUCT, "price": "-1", "name": ""})
    assert response.status_code == 422


def test_product_with_orders_can_not_be_deleted(client, login):
    login("admin@gymshop.test", "Admin123!")
    response = client.post("/admin/products/1/delete", follow_redirects=True)
    assert "appears in orders" in response.get_data(as_text=True)
    assert db.session.get(Product, 1) is not None


def test_only_image_files_can_be_uploaded(client, login):
    login("admin@gymshop.test", "Admin123!")
    data = {**NEW_PRODUCT, "image": (io.BytesIO(b"<?php echo 1; ?>"), "shell.php")}
    response = client.post("/admin/products/new", data=data, content_type="multipart/form-data")
    assert response.status_code == 422


def test_admin_changes_order_status(client, login, read_log):
    login("admin@gymshop.test", "Admin123!")
    client.post("/admin/orders/1/status", data={"status": "shipped"})
    assert db.session.get(Order, 1).status == "shipped"
    assert "| ADMIN_ORDER_STATUS |" in read_log()


def test_admin_can_read_and_download_the_log(client, login):
    login("admin@gymshop.test", "Admin123!")
    assert "LOGIN" in client.get("/admin/logs").get_data(as_text=True)

    response = client.get("/admin/logs/download")
    assert response.status_code == 200
    assert response.headers["Content-Disposition"].startswith("attachment")
