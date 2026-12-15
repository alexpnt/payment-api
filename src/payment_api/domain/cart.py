from collections.abc import Sequence
from decimal import Decimal

from payment_api.domain import messages
from payment_api.domain.errors import CartNotPayableError
from payment_api.domain.models import CartLine, Money


def cart_total(lines: Sequence[CartLine]) -> Money:
    """Simple payment total calculation."""

    # empty cart
    if not lines:
        raise CartNotPayableError(messages.CART_EMPTY)

    # multiple currencies
    currencies = {line.currency for line in lines}
    if len(currencies) > 1:
        raise CartNotPayableError(messages.CART_MIXED_CURRENCIES)

    # invalid amounts
    amount = sum((line.quantity * line.unit_price for line in lines), Decimal(0))
    if amount <= 0:
        raise CartNotPayableError(messages.CART_TOTAL_NOT_POSITIVE)

    return Money(amount=amount, currency=currencies.pop())
