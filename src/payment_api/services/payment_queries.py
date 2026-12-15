"""SQL of the payment flow and a mapping of its rows to domain types."""

from typing import Any

from sqlalchemy import Row, text

from payment_api.domain.models import Payment, PaymentStatus

### Cart queries
### - SELECT_CART: Retrieve the cart owner and status
### - SELECT_CART_LINES: Retrieve cart items and their quantities/price
### - CHECK_OUT_CART: Mark a cart as paid (check out)
SELECT_CART = text("SELECT user_id, status FROM carts WHERE id = :cart_id")
SELECT_CART_LINES = text("""
                SELECT ci.quantity, ci.unit_price, p.currency
                FROM cart_items ci
                JOIN products p ON p.id = ci.product_id
                WHERE ci.cart_id = :cart_id
""")

CHECK_OUT_CART = text(
    "UPDATE carts SET status = 'checked_out', updated_at = NOW() WHERE id = :cart_id"
)

### Payment queries:
### - SELECT_DEFAULT_METHOD: Retrieve the user default payment method
### - INSERT_PENDING_PAYMENT: Create a pending payment. Return no row if there is a conflict
### - UPDATE_PAYMENT: Update the payment status (succeeded or failed)
SELECT_DEFAULT_METHOD = text("""
                SELECT id, provider_token
                FROM user_payment_methods
                WHERE user_id = :user_id
                AND is_default
""")
INSERT_PENDING_PAYMENT = text("""
                INSERT INTO payments (cart_id, payment_method_id, amount, currency, status)
                VALUES (:cart_id, :payment_method_id, :amount, :currency, 'pending')
                ON CONFLICT (cart_id) WHERE status IN ('pending', 'succeeded') DO NOTHING
                RETURNING id, cart_id, status, amount, currency, failure_reason
""")
UPDATE_PAYMENT = text("""
                UPDATE payments
                SET status             = :status,
                    provider_reference = :provider_reference,
                    failure_reason     = :failure_reason,
                    updated_at         = NOW()
                WHERE id = :payment_id AND status = 'pending'
                RETURNING id, cart_id, status, amount, currency, failure_reason
""")


def to_payment(row: Row[Any]) -> Payment:
    """A Payment from a RETURNING row of the payment insert or update."""
    return Payment(
        id=row.id,
        cart_id=row.cart_id,
        status=PaymentStatus(row.status),
        amount=row.amount,
        currency=row.currency,
        failure_reason=row.failure_reason,
    )
