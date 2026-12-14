"""Helpers that create and read the rows the payment tests need, with plain SQL."""

from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import Engine, Row, text

from payment_api.domain.models import PaymentStatus


def insert_payment(engine: Engine, cart_id: UUID, status: PaymentStatus) -> None:
    """Insert a payment for the cart, paid with its owner's default card."""
    reference = "mock_reference" if status is PaymentStatus.SUCCEEDED else None
    with engine.begin() as connection:
        connection.execute(
            text("""
                 INSERT INTO payments
                 (cart_id, payment_method_id, amount, currency, status,
                  provider_reference)
                 VALUES (:cart_id,
                         (SELECT pm.id
                          FROM user_payment_methods pm
                                   JOIN carts c ON c.user_id = pm.user_id
                          WHERE c.id = :cart_id
                            AND pm.is_default),
                         70.00, 'USD', :status, :reference)
                 """),
            {"cart_id": cart_id, "status": status.value, "reference": reference},
        )


def payments_of(engine: Engine, cart_id: UUID) -> Sequence[Row[Any]]:
    """The cart's payments, oldest first."""
    with engine.connect() as connection:
        return connection.execute(
            text("""
                 SELECT id, status, amount, currency, provider_reference, failure_reason
                 FROM payments
                 WHERE cart_id = :cart_id
                 ORDER BY created_at
                 """),
            {"cart_id": cart_id},
        ).all()
