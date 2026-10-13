import logging
from flask import jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.exceptions import HTTPException

from models import db

logger = logging.getLogger(__name__)


class AppError(Exception):
    status_code = 500
    code = "internal_error"

    def __init__(self, message: str, *, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ValidationError(AppError):
    status_code = 400
    code = "validation_error"


class AuthenticationError(AppError):
    status_code = 401
    code = "authentication_error"


class PermissionDeniedError(AppError):
    status_code = 403
    code = "permission_denied"


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"


class InsufficientStockError(AppError):
    status_code = 409
    code = "insufficient_stock"


def error_payload(code: str, message: str, details: dict | None = None):
    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": details or {}
        },
        "message": message  # Backwards compatibility for existing frontend checks
    }


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err: AppError):
        db.session.rollback()
        return jsonify(error_payload(err.code, err.message, err.details)), err.status_code

    @app.errorhandler(IntegrityError)
    def handle_integrity(err):
        db.session.rollback()
        logger.warning("Integrity error: %s", getattr(err, "orig", err))
        return jsonify(error_payload("conflict", "Operation conflicts with existing data")), 409

    @app.errorhandler(SQLAlchemyError)
    def handle_db(err):
        db.session.rollback()
        logger.exception("Database error")
        return jsonify(error_payload("database_error", "A database error occurred")), 500

    @app.errorhandler(HTTPException)
    def handle_http(err: HTTPException):
        return jsonify(error_payload(err.name.lower().replace(" ", "_"), err.description)), err.code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        db.session.rollback()
        logger.exception("Unhandled exception: %s", err)
        return jsonify(error_payload("internal_error", "Something went wrong")), 500
