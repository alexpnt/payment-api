from flask import Flask
from sqlalchemy import inspect, text

from payment_api.adapters.db import db


def test_base_schema_is_loaded(app: Flask) -> None:
    # Act
    with app.app_context():
        tables = inspect(db.engine).get_table_names()

    # Assert
    assert "users" in tables


def test_statements_are_limited_to_ten_seconds(app: Flask) -> None:
    # Act
    with app.app_context(), db.engine.connect() as connection:
        timeout = connection.execute(text("SHOW statement_timeout")).scalar_one()

    # Assert
    assert timeout == "10s"
