from flask import Flask
from sqlalchemy import inspect

from payment_api.adapters.db import db


def test_base_schema_is_loaded(app: Flask) -> None:
    # Act
    with app.app_context():
        tables = inspect(db.engine).get_table_names()

    # Assert
    assert "users" in tables
