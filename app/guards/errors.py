from flask import Flask, jsonify


class GuardError(Exception):
    """A guard refused the request before it reached a provider."""

    def __init__(
        self,
        code: str,
        message: str,
        http_status: int,
        headers: dict[str, str] | None = None,
    ):
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status
        self.headers = headers or {}


def register_guard_error_handler(app: Flask) -> None:
    """Turn every GuardError raised in a route into its JSON error response."""

    @app.errorhandler(GuardError)
    def handle_guard_error(exc: GuardError):
        return jsonify(error=exc.code, message=exc.message), exc.http_status, exc.headers
