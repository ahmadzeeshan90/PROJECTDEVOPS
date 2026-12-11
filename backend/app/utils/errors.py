from flask import jsonify
from werkzeug.exceptions import HTTPException


class APIError(Exception):
    def __init__(self, message: str, status_code: int = 400, error_code: str = None, details: dict = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code or "API_ERROR"
        self.details = details or {}

    def to_dict(self):
        return {
            "error": {
                "code": self.error_code,
                "message": self.message,
                "details": self.details
            }
        }


class ValidationError(APIError):
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, status_code=422, error_code="VALIDATION_ERROR", details=details)


class ModelNotFoundError(APIError):
    def __init__(self, configuration: str):
        super().__init__(
            f"Model for configuration '{configuration}' not found",
            status_code=404,
            error_code="MODEL_NOT_FOUND",
            details={"configuration": configuration}
        )


class ModelLoadError(APIError):
    def __init__(self, message: str):
        super().__init__(
            f"Failed to load model: {message}",
            status_code=503,
            error_code="MODEL_LOAD_ERROR"
        )


def register_error_handlers(app):
    @app.errorhandler(APIError)
    def handle_api_error(error):
        response = jsonify(error.to_dict())
        response.status_code = error.status_code
        return response

    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        response = jsonify({
            "error": {
                "code": error.name.upper().replace(" ", "_"),
                "message": error.description,
                "details": {}
            }
        })
        response.status_code = error.code
        return response

    @app.errorhandler(Exception)
    def handle_generic_exception(error):
        app.logger.exception("Unhandled exception")
        response = jsonify({
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An internal server error occurred",
                "details": {}
            }
        })
        response.status_code = 500
        return response
