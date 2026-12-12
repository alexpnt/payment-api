from decimal import Decimal

import pytest

from payment_api.domain.cart import cart_total
from payment_api.domain.errors import CartNotPayableError
from payment_api.domain.models import CartLine, Money


def test_cart_total_sums_quantity_times_unit_price() -> None:
    # Arrange
    lines = [
        CartLine(quantity=1, unit_price=Decimal("45.00"), currency="USD"),
        CartLine(quantity=2, unit_price=Decimal("12.50"), currency="USD"),
    ]

    # Act
    total = cart_total(lines)

    # Assert
    assert total == Money(amount=Decimal("70.00"), currency="USD")


@pytest.mark.parametrize(
    ("lines", "message"),
    [
        pytest.param([], "Cart is empty", id="empty"),
        pytest.param(
            [
                CartLine(quantity=1, unit_price=Decimal("5.00"), currency="USD"),
                CartLine(quantity=1, unit_price=Decimal("5.00"), currency="EUR"),
            ],
            "Cart mixes currencies",
            id="mixed-currencies",
        ),
        pytest.param(
            [CartLine(quantity=1, unit_price=Decimal("0.00"), currency="USD")],
            "Cart total must be above zero",
            id="zero-total",
        ),
    ],
)
def test_cart_total_rejects_invalid_cart(lines: list[CartLine], message: str) -> None:
    # Act
    with pytest.raises(CartNotPayableError) as error:
        cart_total(lines)

    # Assert
    assert str(error.value) == message
