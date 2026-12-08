from collections.abc import Iterator
from pathlib import Path

import pytest
from flask import Flask
from flask.testing import FlaskClient
from testcontainers.community.postgres import PostgresContainer

from payment_api.adapters.db import db
from payment_api.app import create_app
from payment_api.settings import Settings

BASE_SCHEMA = Path(__file__).parent.parent / "db" / "init.sql"


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    """One PostgreSQL container per test run, created with the base schema."""
    postgres = PostgresContainer("postgres:18-alpine", driver="psycopg")
    postgres.with_volume_mapping(BASE_SCHEMA, "/docker-entrypoint-initdb.d/init.sql")
    with postgres:
        yield postgres.get_connection_url()


@pytest.fixture
def app(database_url: str) -> Iterator[Flask]:
    app = create_app(Settings(database_url=database_url))
    yield app
    with app.app_context():
        db.engine.dispose()


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()
