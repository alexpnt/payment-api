from decimal import Decimal
from http import HTTPStatus

from flask.testing import FlaskClient
from sqlalchemy import Engine, text

from payment_api.domain.models import CartStatus, PaymentStatus
from tests.data.cart import cart_status, create_cart
from tests.data.payment import payments_of


def test_pays_an_active_cart_with_the_default_card(
    client: FlaskClient, engine: Engine
) -> None:
    # Arrange
    cart_id = create_cart(engine)

    # Act
    response = client.post(f"/carts/{cart_id}/payments")

    # Assert
    assert response.status_code == HTTPStatus.CREATED
    [payment] = payments_of(engine, cart_id)
    assert payment.status == PaymentStatus.SUCCEEDED
    assert cart_status(engine, cart_id) == CartStatus.CHECKED_OUT
    assert response.json == {
        "id": str(payment.id),
        "cart_id": str(cart_id),
        "status": "succeeded",
        "amount": "70.00",
        "currency": "USD",
        "failure_reason": None,
    }


def test_charges_the_price_stored_on_the_cart_items(
    client: FlaskClient, engine: Engine
) -> None:
    # Arrange
    cart_id = create_cart(engine)
    with engine.begin() as connection:
        connection.execute(
            text("""
               UPDATE products SET price = price * 2
               WHERE id IN (
                   SELECT product_id FROM cart_items WHERE cart_id = :cart_id
               )
               """),
            {"cart_id": cart_id},
        )

    # Act
    response = client.post(f"/carts/{cart_id}/payments")

    # Assert
    assert response.status_code == HTTPStatus.CREATED
    [payment] = payments_of(engine, cart_id)
    assert payment.amount == Decimal("70.00")
