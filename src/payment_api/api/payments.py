"""Payment endpoint."""

from http import HTTPStatus
from uuid import UUID

from flask import Blueprint

from payment_api.adapters.db import db
from payment_api.domain.models import ChargeCard, Payment, PaymentStatus
from payment_api.services.payments import PaymentService

HTTP_STATUS_BY_PAYMENT_STATUS = {
    PaymentStatus.SUCCEEDED: HTTPStatus.CREATED,
    PaymentStatus.PENDING: HTTPStatus.ACCEPTED,
    PaymentStatus.FAILED: HTTPStatus.PAYMENT_REQUIRED,
}


def payment_json(payment: Payment) -> dict[str, str | None]:
    return {
        "id": str(payment.id),
        "cart_id": str(payment.cart_id),
        "status": payment.status.value,
        "amount": str(payment.amount),
        "currency": payment.currency,
        "failure_reason": payment.failure_reason,
    }


def payments_blueprint(charge: ChargeCard) -> Blueprint:
    """payment endpoint"""
    blueprint = Blueprint("payments", __name__)

    @blueprint.post("/carts/<uuid:cart_id>/payments")
    def pay_cart(cart_id: UUID) -> tuple[dict[str, str | None], HTTPStatus]:
        payment = PaymentService(db.engine, charge).start_payment(cart_id)
        return payment_json(payment), HTTP_STATUS_BY_PAYMENT_STATUS[payment.status]

    return blueprint
