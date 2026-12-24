"""Application exceptions. Each one knows which HTTP status code the visitor should receive."""


class AppError(Exception):
    status_code = 500
    default_message = "An unexpected error occurred."

    def __init__(self, message=None):
        super().__init__(message or self.default_message)
        self.message = message or self.default_message


class NotFoundError(AppError):
    status_code = 404
    default_message = "The page you are looking for does not exist."


class ForbiddenError(AppError):
    status_code = 403
    default_message = "You do not have permission to view this page."


class ValidationError(AppError):
    """Invalid form data. Keeps one error message per field."""

    status_code = 422
    default_message = "The submitted data is not valid."

    def __init__(self, errors, message=None):
        super().__init__(message)
        self.errors = errors


class PaymentError(AppError):
    status_code = 502
    default_message = "The payment could not be processed. Please try again."
