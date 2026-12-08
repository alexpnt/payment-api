from http import HTTPStatus

from flask import Flask
from flask.testing import FlaskClient


def test_unknown_route_returns_json(client: FlaskClient) -> None:
    # Act
    response = client.get("/nope")

    # Assert
    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json is not None
    assert "error" in response.json


def test_unexpected_error_hides_details(app: Flask) -> None:
    # Arrange
    @app.get("/boom")
    def boom() -> str:
        raise RuntimeError("secret detail")

    # Act
    response = app.test_client().get("/boom")

    # Assert
    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR
    assert response.json == {"error": HTTPStatus.INTERNAL_SERVER_ERROR.phrase}
