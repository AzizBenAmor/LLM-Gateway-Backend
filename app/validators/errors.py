from flask import Flask, jsonify


class ValidationError(Exception):
    """The request body is malformed. `errors` maps each bad field to why it is bad."""

    def __init__(self, errors: dict[str, str]):
        super().__init__("Invalid request")
        self.errors = errors


def register_validation_error_handler(app: Flask) -> None:
    """Turn every ValidationError raised in a route into a 400 response."""

    @app.errorhandler(ValidationError)
    def handle_validation_error(exc: ValidationError):
        return jsonify(error="invalid_request", message="Invalid request", fields=exc.errors), 400
