from typing import Any


class AppError(Exception):
    status_code = 400
    code = "BAD_REQUEST"

    def __init__(
        self,
        message: str,
        code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        self.details = details


class NotFoundError(AppError):
    status_code = 404

    def __init__(self, resource: str, key: object) -> None:
        super().__init__(
            f"{resource} not found.",
            code=f"{resource.upper().replace(' ', '_')}_NOT_FOUND",
            details={"key": str(key)},
        )


class ConflictError(AppError):
    status_code = 409
    code = "CONFLICT"


class AuthenticationError(AppError):
    status_code = 401
    code = "INVALID_CREDENTIALS"

    def __init__(
        self, message: str = "Invalid email or password.", code: str | None = None
    ) -> None:
        super().__init__(message, code)


class PermissionDeniedError(AppError):
    status_code = 403
    code = "FORBIDDEN"

    def __init__(
        self,
        message: str = "You do not have permission to do this.",
        code: str | None = None,
    ) -> None:
        super().__init__(message, code)


class BusinessRuleError(AppError):
    status_code = 422
    code = "BUSINESS_RULE"


class TooManyRequestsError(AppError):
    status_code = 429
    code = "TOO_MANY_REQUESTS"


class UpstreamError(AppError):
    status_code = 503
    code = "UPSTREAM_UNAVAILABLE"
