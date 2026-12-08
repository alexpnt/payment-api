from http import HTTPStatus

from flask.testing import FlaskClient

from payment_api.app import create_app
from payment_api.settings import Settings


def test_live(client: FlaskClient) -> None:
    # Act
    response = client.get("/health/live")

    # Assert
    assert response.status_code == HTTPStatus.OK


def test_ready_when_database_is_reachable(client: FlaskClient) -> None:
    # Act
    response = client.get("/health/ready")

    # Assert
    assert response.status_code == HTTPStatus.OK


def test_ready_when_database_is_unreachable() -> None:
    # Arrange
    settings = Settings(database_url="postgresql+psycopg://x:x@127.0.0.1:1/x")
    client = create_app(settings).test_client()

    # Act
    response = client.get("/health/ready")

    # Assert
    assert response.status_code == HTTPStatus.SERVICE_UNAVAILABLE
