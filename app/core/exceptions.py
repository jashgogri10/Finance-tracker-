"""Custom application exception hierarchy."""


class AppError(Exception):
    """Base class for all application-level errors.

    Attributes:
        message: Human-readable error description.
        status_code: HTTP status code to return.
    """

    def __init__(self, message: str, status_code: int = 400) -> None:
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundError(AppError):
    """Raised when a requested resource does not exist."""

    def __init__(self, resource: str = "Resource") -> None:
        super().__init__(message=f"{resource} not found.", status_code=404)


class UnauthorizedError(AppError):
    """Raised when authentication credentials are missing or invalid."""

    def __init__(self, message: str = "Invalid or missing authentication credentials.") -> None:
        super().__init__(message=message, status_code=401)


class ForbiddenError(AppError):
    """Raised when the authenticated user lacks permission for an action."""

    def __init__(self, message: str = "You do not have permission to perform this action.") -> None:
        super().__init__(message=message, status_code=403)


class ConflictError(AppError):
    """Raised when a create/update operation violates a uniqueness constraint."""

    def __init__(self, message: str = "A conflict occurred with an existing resource.") -> None:
        super().__init__(message=message, status_code=409)


class ValidationError(AppError):
    """Raised when domain-level business validation fails."""

    def __init__(self, message: str) -> None:
        super().__init__(message=message, status_code=422)
