"""Unit tests for form validation and the slug helper."""

import pytest

from gymshop.exceptions import ValidationError
from gymshop.helpers import is_safe_redirect, slugify
from gymshop.validators import FormValidator


def test_required_fails_for_empty_or_blank_values():
    validator = FormValidator({"name": "   "}).required("name", "Nume").required("email", "Email")
    assert set(validator.errors) == {"name", "email"}


def test_email_rule_rejects_invalid_address():
    assert "email" in FormValidator({"email": "not-an-email"}).email("email", "Email").errors


def test_valid_data_passes():
    validator = (
        FormValidator({"email": "client@gymshop.test", "password": "Secret123", "confirm": "Secret123", "stock": "15"})
        .required("email", "Email")
        .email("email", "Email")
        .min_length("password", "Parolă", 8)
        .matches("confirm", "password", "Confirmare")
        .integer("stock", "Stoc", 0, 100)
    )
    assert validator.is_valid()


def test_integer_rule_checks_range_and_format():
    validator = FormValidator({"a": "11", "b": "abc", "c": "5"})
    validator.integer("a", "A", 1, 10).integer("b", "B", 1, 10).integer("c", "C", 1, 10)
    assert list(validator.errors) == ["a", "b"]


def test_number_rule_rejects_values_that_are_not_real_prices():
    for value in ("nan", "inf", "-5", "abc"):
        assert not FormValidator({"price": value}).number("price", "Preț", 0.01).is_valid()
    assert FormValidator({"price": "49.90"}).number("price", "Preț", 0.01).is_valid()


def test_validate_raises_exception_with_errors():
    with pytest.raises(ValidationError) as error:
        FormValidator({"price": "-5"}).number("price", "Preț", 0.01).validate()
    assert error.value.status_code == 422
    assert "price" in error.value.errors


def test_slugify_removes_romanian_letters_and_symbols():
    assert slugify("Creatină Monohidrat 300g") == "creatina-monohidrat-300g"
    assert slugify("  Ștrudel -- Țară!! ") == "strudel-tara"


def test_only_local_redirects_are_safe():
    assert is_safe_redirect("/orders")
    assert not is_safe_redirect("//evil.example.com")
    assert not is_safe_redirect("/\\evil.example.com")
    assert not is_safe_redirect("https://evil.example.com")
    assert not is_safe_redirect("")
