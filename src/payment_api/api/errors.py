import logging
from http import HTTPStatus

from flask import Flask
from werkzeug.exceptions import HTTPException

from payment_api.domain.errors import CartNotFoundError, CartNotPayableError

logger = logging.getLogger(__name__)


def register_error_handlers(app: Flask) -> None:
    """Standardise errors message structures."""

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException) -> tuple[dict[str, str | None], int]:
        status = error.code or HTTPStatus.INTERNAL_SERVER_ERROR
        return {"error": error.description}, status

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception) -> tuple[dict[str, str], HTTPStatus]:
        logger.error("Unhandled error", exc_info=error)
        status = HTTPStatus.INTERNAL_SERVER_ERROR
        return {"error": status.phrase}, status

    @app.errorhandler(CartNotPayableError)
    def handle_cart_not_payable(
        error: CartNotPayableError,
    ) -> tuple[dict[str, str], HTTPStatus]:
        return {"error": str(error)}, HTTPStatus.CONFLICT

    @app.errorhandler(CartNotFoundError)
    def handle_cart_not_found(
        error: CartNotFoundError,
    ) -> tuple[dict[str, str], HTTPStatus]:
        return {"error": str(error)}, HTTPStatus.NOT_FOUND
