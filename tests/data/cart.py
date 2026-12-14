"""Helpers for create and read carts, with plain SQL."""

from collections.abc import Sequence
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import Engine, text

from payment_api.domain.models import CartStatus

DEFAULT_ITEMS = ((1, Decimal("45.00")), (2, Decimal("12.50")))  # total 70.00 USD


def create_cart(
    engine: Engine,
    *,
    items: Sequence[tuple[int, Decimal]] = DEFAULT_ITEMS,
    status: CartStatus = CartStatus.ACTIVE,
    token: str | None = "tok_test_visa",
) -> UUID:
    """Create a fully usable cart."""
    user_id, cart_id = uuid4(), uuid4()
    with engine.begin() as connection:
        # create a user
        connection.execute(
            text("""
                 INSERT INTO users (id, email, name)
                 VALUES (:id, :email, 'Test user')
                 """),
            {"id": user_id, "email": f"{user_id}@example.com"},
        )

        # create a cart linked to the user
        connection.execute(
            text("""
                 INSERT INTO carts (id, user_id, status)
                 VALUES (:id, :user_id, :status)
                 """),
            {"id": cart_id, "user_id": user_id, "status": status.value},
        )

        for quantity, unit_price in items:
            product_id = uuid4()
            # create a product
            connection.execute(
                text("""
                     INSERT INTO products
                         (id, name, price)
                     VALUES (:id, 'Test product', :price)
                     """),
                {"id": product_id, "price": unit_price},
            )
            # update the cart with each product item
            connection.execute(
                text("""
                     INSERT INTO cart_items
                         (cart_id, product_id, quantity, unit_price)
                     VALUES (:cart_id, :product_id, :quantity, :unit_price)
                     """),
                {
                    "cart_id": cart_id,
                    "product_id": product_id,
                    "quantity": quantity,
                    "unit_price": unit_price,
                },
            )
        if token is not None:
            connection.execute(
                text("""
                     INSERT INTO user_payment_methods
                         (user_id, provider_token, is_default)
                     VALUES (:user_id, :token, TRUE)
                     """),
                {"user_id": user_id, "token": token},
            )
    return cart_id


def cart_status(engine: Engine, cart_id: UUID) -> CartStatus:
    """The current status of the cart."""
    with engine.connect() as connection:
        status = connection.execute(
            text("SELECT status FROM carts WHERE id = :cart_id"),
            {"cart_id": cart_id},
        ).scalar_one()
    return CartStatus(status)
