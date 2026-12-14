"""Helpers for create and read carts, with plain SQL."""

from collections.abc import Sequence
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import Engine, text

from payment_api.domain.models import CartStatus
from tests.data.user import create_user

DEFAULT_ITEMS = ((1, Decimal("45.00")), (2, Decimal("12.50")))  # total 70.00 USD


def create_cart(
    engine: Engine,
    *,
    user_id: UUID | None = None,
    items: Sequence[tuple[int, Decimal]] = DEFAULT_ITEMS,
    status: CartStatus = CartStatus.ACTIVE,
) -> UUID:
    """Create a cart with items, owned by user_id or by a new user"""
    owner_id = create_user(engine) if user_id is None else user_id
    cart_id = uuid4()
    with engine.begin() as connection:
        # create a cart linked to the user
        connection.execute(
            text("""
                 INSERT INTO carts (id, user_id, status)
                 VALUES (:id, :user_id, :status)
                 """),
            {"id": cart_id, "user_id": owner_id, "status": status.value},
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
    return cart_id


def cart_status(engine: Engine, cart_id: UUID) -> CartStatus:
    """The current status of the cart."""
    with engine.connect() as connection:
        status = connection.execute(
            text("SELECT status FROM carts WHERE id = :cart_id"),
            {"cart_id": cart_id},
        ).scalar_one()
    return CartStatus(status)
