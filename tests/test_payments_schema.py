import pytest
from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError

from payment_api.domain.models import PaymentStatus
from tests.data.cart import create_cart
from tests.data.payment import insert_payment, payments_of

UNIQUE_PAYMENT_INDEX = "uq_payments_cart_id_pending_or_succeeded"


@pytest.mark.parametrize(
    "first_status", [PaymentStatus.PENDING, PaymentStatus.SUCCEEDED]
)
def test_second_open_payment_for_a_cart_is_rejected(
    engine: Engine, first_status: PaymentStatus
) -> None:
    # Arrange
    cart_id = create_cart(engine)
    insert_payment(engine, cart_id, first_status)

    # Act
    with pytest.raises(IntegrityError) as error:
        insert_payment(engine, cart_id, PaymentStatus.PENDING)

    # Assert
    assert UNIQUE_PAYMENT_INDEX in str(error.value)


def test_failed_payment_does_not_block_a_new_pending_one(engine: Engine) -> None:
    # Arrange
    cart_id = create_cart(engine)
    insert_payment(engine, cart_id, PaymentStatus.FAILED)

    # Act
    insert_payment(engine, cart_id, PaymentStatus.PENDING)

    # Assert
    statuses = [payment.status for payment in payments_of(engine, cart_id)]
    assert statuses == [PaymentStatus.FAILED, PaymentStatus.PENDING]
