"""Functional tests: public pages, SEO files, login and access rights."""

import pytest


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/products/",
        "/products/?category=creatine&search=crea&sort=price_asc",
        "/products/creatine-monohydrate-300g",
        "/about",
        "/login",
        "/register",
        "/cart/",
    ],
)
def test_public_pages_open(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert b'<html lang="en">' in response.data


def test_unknown_pages_return_404(client):
    assert client.get("/does-not-exist").status_code == 404
    assert client.get("/products/does-not-exist").status_code == 404
    assert client.get("/products/?category=does-not-exist").status_code == 404


def test_search_filters_products(client):
    page = client.get("/products/?search=whey").get_data(as_text=True)
    assert "Whey Protein Chocolate 2kg" in page
    assert "Creatine Monohydrate 300g" not in page


def test_product_page_has_seo_tags(client):
    page = client.get("/products/creatine-monohydrate-300g").get_data(as_text=True)
    assert "<title>Creatine Monohydrate 300g | GymShop</title>" in page
    assert '<meta name="description"' in page
    assert '<link rel="canonical" href="http://localhost/products/creatine-monohydrate-300g">' in page
    assert '"@type": "Product"' in page


def test_robots_and_sitemap(client):
    robots = client.get("/robots.txt").get_data(as_text=True)
    assert "Disallow: /admin" in robots
    assert "Sitemap: http://localhost/sitemap.xml" in robots

    sitemap = client.get("/sitemap.xml")
    assert sitemap.mimetype == "application/xml"
    assert b"<loc>http://localhost/products/whey-isolate-vanilla-1kg</loc>" in sitemap.data


def test_login_with_wrong_password_is_rejected_and_logged(client, read_log):
    response = client.post("/login", data={"email": "client@gymshop.test", "password": "wrong"})
    assert response.status_code == 422
    assert "| LOGIN_FAILED |" in read_log()


def test_register_creates_account_and_logs_in(client, read_log):
    response = client.post(
        "/register",
        data={
            "full_name": "Ion Test",
            "email": "ion@gymshop.test",
            "password": "Parola123",
            "password_confirmation": "Parola123",
        },
    )
    assert response.status_code == 302
    assert "Ion Test" in client.get("/").get_data(as_text=True)
    assert "| REGISTER |" in read_log()


def test_register_rejects_existing_email(client):
    response = client.post(
        "/register",
        data={
            "full_name": "Jane Doe",
            "email": "client@gymshop.test",
            "password": "Parola123",
            "password_confirmation": "Parola123",
        },
    )
    assert response.status_code == 422
    assert "already exists" in response.get_data(as_text=True)


def test_guests_are_sent_to_login(client):
    response = client.get("/orders")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_customers_can_not_open_admin_pages(client, login, read_log):
    login()
    assert client.get("/admin/").status_code == 403
    assert "| ACCESS_DENIED |" in read_log()


def test_customer_can_not_see_other_customers_orders(client):
    client.post(
        "/register",
        data={
            "full_name": "Jane Doe",
            "email": "alt@gymshop.test",
            "password": "Parola123",
            "password_confirmation": "Parola123",
        },
    )
    assert client.get("/orders/1").status_code == 403
