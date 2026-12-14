from uuid import UUID, uuid4

from sqlalchemy import Engine, text


def create_user(engine: Engine, *, token: str | None = "tok_test_visa") -> UUID:
    """Create a user and, unless token is None, a default card."""
    user_id = uuid4()
    with engine.begin() as connection:
        connection.execute(
            text("""
                 INSERT INTO users (id, email, name)
                 VALUES (:id, :email, 'Test user')
                 """),
            {"id": user_id, "email": f"{user_id}@example.com"},
        )
    if token is not None:
        add_default_card(engine, user_id, token)
    return user_id


def add_default_card(engine: Engine, user_id: UUID, token: str) -> None:
    """Add a default payment method to the user."""
    with engine.begin() as connection:
        connection.execute(
            text("""
                 INSERT INTO user_payment_methods (user_id, provider_token, is_default)
                 VALUES (:user_id, :token, TRUE)
                 """),
            {"user_id": user_id, "token": token},
        )
