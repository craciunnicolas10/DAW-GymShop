"""Application exceptions. Each one knows which HTTP status code the visitor should receive."""


class AppError(Exception):
    status_code = 500
    default_message = "A apărut o eroare neașteptată."

    def __init__(self, message=None):
        super().__init__(message or self.default_message)
        self.message = message or self.default_message


class NotFoundError(AppError):
    status_code = 404
    default_message = "Pagina căutată nu există."


class ForbiddenError(AppError):
    status_code = 403
    default_message = "Nu ai drepturi pentru a accesa această pagină."


class ValidationError(AppError):
    """Invalid form data. Keeps one error message per field."""

    status_code = 422
    default_message = "Datele introduse nu sunt valide."

    def __init__(self, errors, message=None):
        super().__init__(message)
        self.errors = errors


class PaymentError(AppError):
    status_code = 502
    default_message = "Plata nu a putut fi procesată. Te rugăm să încerci din nou."
