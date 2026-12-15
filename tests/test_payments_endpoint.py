from decimal import Decimal
from http import HTTPStatus
from uuid import uuid4

import pytest
from flask.testing import FlaskClient
from sqlalchemy import Engine, text

from payment_api.domain.errors import PaymentProviderError
from payment_api.domain.models import (
    CartStatus,
    ChargeCard,
    ChargeRequest,
    ChargeResult,
    PaymentStatus,
)
from tests.data.cart import cart_status, create_cart
from tests.data.payment import payments_of
from tests.data.user import create_user


class TestPayingACart:
    def test_pays_with_the_default_card(
        self, client: FlaskClient, engine: Engine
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
        self, client: FlaskClient, engine: Engine
    ) -> None:
        # Arrange
        cart_id = create_cart(engine)
        with engine.begin() as connection:
            connection.execute(
                text("""
                     UPDATE products
                     SET price = price * 2
                     WHERE id IN (SELECT product_id
                                  FROM cart_items
                                  WHERE cart_id = :cart_id)
                     """),
                {"cart_id": cart_id},
            )

        # Act
        response = client.post(f"/carts/{cart_id}/payments")

        # Assert
        assert response.status_code == HTTPStatus.CREATED
        [payment] = payments_of(engine, cart_id)
        assert payment.amount == Decimal("70.00")


class TestDeclinedCard:
    def test_records_a_failed_payment(
        self, client: FlaskClient, engine: Engine
    ) -> None:
        # Arrange
        user_id = create_user(engine, token="tok_test_decline")
        cart_id = create_cart(engine, user_id=user_id)
        # Act
        response = client.post(f"/carts/{cart_id}/payments")

        # Assert
        assert response.status_code == HTTPStatus.PAYMENT_REQUIRED
        [payment] = payments_of(engine, cart_id)
        assert payment.status == PaymentStatus.FAILED
        assert payment.failure_reason == "card_declined"
        assert cart_status(engine, cart_id) == CartStatus.ACTIVE
        assert response.json == {
            "id": str(payment.id),
            "cart_id": str(cart_id),
            "status": "failed",
            "amount": "70.00",
            "currency": "USD",
            "failure_reason": "card_declined",
        }

    def test_cart_can_be_paid_again(self, client: FlaskClient, engine: Engine) -> None:
        # Arrange
        user_id = create_user(engine, token="tok_test_decline")
        cart_id = create_cart(engine, user_id=user_id)
        client.post(f"/carts/{cart_id}/payments")
        with engine.begin() as connection:
            connection.execute(
                text("""
                     UPDATE user_payment_methods
                     SET provider_token = 'tok_test_visa'
                     WHERE user_id = (SELECT user_id FROM carts WHERE id = :cart_id)
                     """),
                {"cart_id": cart_id},
            )

        # Act
        response = client.post(f"/carts/{cart_id}/payments")

        # Assert
        assert response.status_code == HTTPStatus.CREATED
        statuses = [payment.status for payment in payments_of(engine, cart_id)]
        assert statuses == [PaymentStatus.FAILED, PaymentStatus.SUCCEEDED]
        assert cart_status(engine, cart_id) == CartStatus.CHECKED_OUT


class TestProviderGivesNoAnswer:
    @pytest.fixture
    def charge(self) -> ChargeCard:
        """Override fixture to use custom provider that emulates a no-answer"""

        def silent_provider(_request: ChargeRequest) -> ChargeResult:
            raise PaymentProviderError("No answer")

        return silent_provider

    def test_leaves_the_payment_pending(
        self, client: FlaskClient, engine: Engine
    ) -> None:
        # Arrange
        cart_id = create_cart(engine)

        # Act
        response = client.post(f"/carts/{cart_id}/payments")

        # Assert
        assert response.status_code == HTTPStatus.ACCEPTED
        [payment] = payments_of(engine, cart_id)
        assert payment.status == PaymentStatus.PENDING
        assert cart_status(engine, cart_id) == CartStatus.ACTIVE
        assert response.json == {
            "id": str(payment.id),
            "cart_id": str(cart_id),
            "status": "pending",
            "amount": "70.00",
            "currency": "USD",
            "failure_reason": None,
        }

    def test_blocks_new_attempts(self, client: FlaskClient, engine: Engine) -> None:
        # Arrange
        cart_id = create_cart(engine)
        client.post(f"/carts/{cart_id}/payments")

        # Act
        response = client.post(f"/carts/{cart_id}/payments")

        # Assert
        assert response.status_code == HTTPStatus.CONFLICT
        assert response.json == {
            "error": "A payment for this cart is already in progress"
        }
        assert len(payments_of(engine, cart_id)) == 1


class TestCartCannotBePaid:
    @pytest.mark.parametrize("status", [CartStatus.CHECKED_OUT, CartStatus.ABANDONED])
    def test_refuses_an_inactive_cart(
        self, client: FlaskClient, engine: Engine, status: CartStatus
    ) -> None:
        # Arrange
        cart_id = create_cart(engine, status=status)

        # Act
        response = client.post(f"/carts/{cart_id}/payments")

        # Assert
        assert response.status_code == HTTPStatus.CONFLICT
        assert response.json == {"error": f"Cart is {status.value}"}
        assert payments_of(engine, cart_id) == []

    def test_refuses_a_cart_that_is_already_paid(
        self, client: FlaskClient, engine: Engine
    ) -> None:
        # Arrange
        cart_id = create_cart(engine)
        client.post(f"/carts/{cart_id}/payments")

        # Act
        response = client.post(f"/carts/{cart_id}/payments")

        # Assert
        assert response.status_code == HTTPStatus.CONFLICT
        assert response.json == {"error": "Cart is checked_out"}
        assert len(payments_of(engine, cart_id)) == 1

    def test_refuses_an_empty_cart(self, client: FlaskClient, engine: Engine) -> None:
        # Arrange
        cart_id = create_cart(engine, items=[])

        # Act
        response = client.post(f"/carts/{cart_id}/payments")

        # Assert
        assert response.status_code == HTTPStatus.CONFLICT
        assert response.json == {"error": "Cart is empty"}
        assert payments_of(engine, cart_id) == []

    def test_refuses_an_owner_without_a_default_card(
        self, client: FlaskClient, engine: Engine
    ) -> None:
        # Arrange
        user_id = create_user(engine, token=None)
        cart_id = create_cart(engine, user_id=user_id)

        # Act
        response = client.post(f"/carts/{cart_id}/payments")

        # Assert
        assert response.status_code == HTTPStatus.CONFLICT
        assert response.json == {
            "error": "The cart owner has no default payment method"
        }
        assert payments_of(engine, cart_id) == []


class TestUnknownCart:
    def test_answers_not_found(self, client: FlaskClient) -> None:
        # Arrange
        cart_id = uuid4()

        # Act
        response = client.post(f"/carts/{cart_id}/payments")

        # Assert
        assert response.status_code == HTTPStatus.NOT_FOUND
        assert response.json == {"error": "Cart not found"}

    def test_answers_not_found_for_a_malformed_id(self, client: FlaskClient) -> None:
        # Act
        response = client.post("/carts/not-a-uuid/payments")

        # Assert
        assert response.status_code == HTTPStatus.NOT_FOUND
