"""Orchestration services: use cases that coordinate the domain, the database and the provider."""

import logging
from typing import Any
from uuid import UUID

from sqlalchemy import Connection, Engine, Row

from payment_api.domain import messages
from payment_api.domain.cart import cart_total
from payment_api.domain.errors import (
    CartNotFoundError,
    CartNotPayableError,
    PaymentProviderError,
)
from payment_api.domain.models import (
    CartLine,
    CartStatus,
    ChargeCard,
    ChargeRequest,
    ChargeResult,
    Money,
    Payment,
    PaymentStatus,
)
from payment_api.services import payment_queries as queries

logger = logging.getLogger(__name__)


class PaymentService:
    def __init__(self, engine: Engine, charge: ChargeCard) -> None:
        self._engine = engine
        self._charge = charge

    def start_payment(self, cart_id: UUID) -> Payment:
        """Main payment flow: create a pending payment row; charge; checkout"""

        # create a pending payment row under a transaction
        payment, provider_token = self._create_pending_payment(cart_id)  # tx 1

        request = ChargeRequest(
            payment_id=payment.id,
            provider_token=provider_token,
            amount=payment.amount,
            currency=payment.currency,
        )
        # call the payment provider and charge the user card
        try:
            result = self._charge(request)  # network call
        except PaymentProviderError:
            logger.exception(
                "No answer from the provider for payment %s; it stays pending",
                payment.id,
            )
            return payment

        logger.info(
            "Provider answered for payment %s: reference %s",
            payment.id,
            result.provider_reference,
        )
        # checkout by recording the result (cart and payment) under a transaction
        return self._record_result(payment, result)  # tx 2

    def _create_pending_payment(self, cart_id: UUID) -> tuple[Payment, str]:

        # run inside a transaction: calculate cart total + create a pending payment
        with self._engine.begin() as connection:
            # get the cart
            cart = self._get_cart(connection, cart_id)

            # compute cart total
            total = self._compute_cart_total(connection, cart_id)

            # get the user default card
            method = self._get_user_default_method(connection, cart.user_id)

            # create the pending payment
            row = connection.execute(
                queries.INSERT_PENDING_PAYMENT,
                {
                    "cart_id": cart_id,
                    "payment_method_id": method.id,
                    "amount": total.amount,
                    "currency": total.currency,
                },
            ).one_or_none()
            if row is None:
                raise CartNotPayableError(messages.PAYMENT_ALREADY_IN_PROGRESS)

        return queries.to_payment(row), method.provider_token

    @staticmethod
    def _get_cart(connection: Connection, cart_id: UUID) -> Row[Any]:
        """Retrieve the cart, given its id. Raise if the cart is unknown or not active."""
        cart = connection.execute(
            queries.SELECT_CART, {"cart_id": cart_id}
        ).one_or_none()
        if cart is None:
            raise CartNotFoundError(messages.CART_NOT_FOUND)
        if cart.status != CartStatus.ACTIVE:
            raise CartNotPayableError(
                messages.CART_NOT_ACTIVE.format(status=cart.status)
            )
        return cart

    @staticmethod
    def _compute_cart_total(connection: Connection, cart_id: UUID) -> Money:
        """Calculate the cart total from its items. Raise if the cart is invalid."""
        lines = connection.execute(
            queries.SELECT_CART_LINES, {"cart_id": cart_id}
        ).all()
        return cart_total(
            [
                CartLine(
                    quantity=line.quantity,
                    unit_price=line.unit_price,
                    currency=line.currency,
                )
                for line in lines
            ]
        )

    @staticmethod
    def _get_user_default_method(connection: Connection, user_id: UUID) -> Row[Any]:
        """Retrieve the user's default payment method. Raise if there is none."""
        method = connection.execute(
            queries.SELECT_DEFAULT_METHOD, {"user_id": user_id}
        ).one_or_none()
        if method is None:
            raise CartNotPayableError(messages.NO_DEFAULT_PAYMENT_METHOD)
        return method

    def _record_result(self, payment: Payment, result: ChargeResult) -> Payment:
        status = PaymentStatus.SUCCEEDED if result.succeeded else PaymentStatus.FAILED

        # run inside a transaction:
        # - move the payment status to either succeeded or failed
        # - check out cart
        with self._engine.begin() as connection:
            row = connection.execute(
                queries.UPDATE_PAYMENT,
                {
                    "payment_id": payment.id,
                    "status": status.value,
                    "provider_reference": result.provider_reference,
                    "failure_reason": result.failure_reason,
                },
            ).one_or_none()
            if row is None:
                raise RuntimeError(f"Payment {payment.id} is no longer pending")
            if result.succeeded:
                connection.execute(queries.CHECK_OUT_CART, {"cart_id": payment.cart_id})
        logger.info("Payment %s is %s", payment.id, status.value)
        return queries.to_payment(row)
