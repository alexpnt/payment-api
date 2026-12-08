import logging
from collections.abc import Callable
from enum import StrEnum
from http import HTTPStatus

from flask import Blueprint

logger = logging.getLogger(__name__)


class HealthStatus(StrEnum):
    OK = "ok"
    UNAVAILABLE = "unavailable"


def health_blueprint(ping_database: Callable[[], None]) -> Blueprint:
    """Live and ready endpoints"""
    blueprint = Blueprint("health", __name__, url_prefix="/health")

    @blueprint.get("/live")
    def live() -> dict[str, HealthStatus]:
        return {"status": HealthStatus.OK}

    @blueprint.get("/ready")
    def ready() -> tuple[dict[str, HealthStatus], HTTPStatus]:
        try:
            ping_database()
        except Exception:
            logger.exception("Database is not reachable")
            return {"status": HealthStatus.UNAVAILABLE}, HTTPStatus.SERVICE_UNAVAILABLE
        return {"status": HealthStatus.OK}, HTTPStatus.OK

    return blueprint
