"""Form validation with chainable rules.

FormValidator(request.form).required("email", "Email").email("email", "Email").validate()
"""

import re

from .exceptions import ValidationError

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class FormValidator:
    def __init__(self, data):
        self.data = data
        self.errors = {}

    def value(self, field):
        return str(self.data.get(field, "") or "").strip()

    def required(self, field, label):
        if self.value(field) == "":
            self._add_error(field, f"Câmpul „{label}” este obligatoriu.")
        return self

    def email(self, field, label):
        value = self.value(field)
        if value and not EMAIL_PATTERN.match(value):
            self._add_error(field, f"„{label}” nu este o adresă de email validă.")
        return self

    def min_length(self, field, label, minimum):
        value = self.value(field)
        if value and len(value) < minimum:
            self._add_error(field, f"„{label}” trebuie să aibă cel puțin {minimum} caractere.")
        return self

    def max_length(self, field, label, maximum):
        if len(self.value(field)) > maximum:
            self._add_error(field, f"„{label}” poate avea cel mult {maximum} caractere.")
        return self

    def number(self, field, label, minimum=0, maximum=1_000_000):
        value = self.value(field)
        if not value:
            return self
        try:
            is_allowed = minimum <= float(value) <= maximum  # False for "nan" and "inf" too
        except ValueError:
            is_allowed = False
        if not is_allowed:
            self._add_error(field, f"„{label}” trebuie să fie un număr între {minimum} și {maximum}.")
        return self

    def integer(self, field, label, minimum=0, maximum=1_000_000):
        value = self.value(field)
        if value and (not value.isdecimal() or not minimum <= int(value) <= maximum):
            self._add_error(field, f"„{label}” trebuie să fie un număr întreg între {minimum} și {maximum}.")
        return self

    def matches(self, field, other_field, label):
        if self.value(field) != self.value(other_field):
            self._add_error(field, f"„{label}” nu coincide.")
        return self

    def pattern(self, field, regex, message):
        value = self.value(field)
        if value and not re.fullmatch(regex, value):
            self._add_error(field, message)
        return self

    def choice(self, field, label, allowed_values):
        value = self.value(field)
        if value and value not in allowed_values:
            self._add_error(field, f"Valoarea aleasă pentru „{label}” nu este permisă.")
        return self

    def is_valid(self):
        return not self.errors

    def validate(self):
        """Raise ValidationError when at least one rule failed."""
        if self.errors:
            raise ValidationError(self.errors)

    def _add_error(self, field, message):
        # Only the first error of every field is kept.
        self.errors.setdefault(field, message)
