from collections.abc import Iterator
from pathlib import Path

import pytest
from flask import Flask
from flask.testing import FlaskClient
from flask_migrate import upgrade
from sqlalchemy import Engine, create_engine
from testcontainers.community.postgres import PostgresContainer

from payment_api.adapters import payment_provider
from payment_api.adapters.db import db
from payment_api.app import create_app
from payment_api.domain.models import ChargeCard
from payment_api.settings import Settings

BASE_SCHEMA = Path(__file__).parent.parent / "db" / "init.sql"
MIGRATIONS = Path(__file__).parent.parent / "migrations"


def apply_migrations(database_url: str) -> None:
    """Run latest migrations in a throwaway app"""
    app = create_app(Settings(database_url=database_url))
    with app.app_context():
        # flask db upgrade
        upgrade(directory=MIGRATIONS)
        db.engine.dispose()


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    """Test PSQL container, with migrations up to date"""
    postgres = PostgresContainer("postgres:18-alpine", driver="psycopg")
    postgres.with_volume_mapping(BASE_SCHEMA, "/docker-entrypoint-initdb.d/init.sql")
    with postgres:
        url = postgres.get_connection_url()
        apply_migrations(url)
        yield url


@pytest.fixture(scope="session")
def engine(database_url: str) -> Iterator[Engine]:
    """Engine used for test data and assertions"""
    engine = create_engine(database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def charge() -> ChargeCard:
    """The mock provider the test app uses."""
    return payment_provider.charge


@pytest.fixture
def app(database_url: str, charge: ChargeCard) -> Iterator[Flask]:
    """Test app used across tests"""
    app = create_app(Settings(database_url=database_url), charge=charge)
    yield app
    with app.app_context():
        db.engine.dispose()


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    """Test client used across tests"""
    return app.test_client()
