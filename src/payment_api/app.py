"""Main application"""

import logging

from flask import Flask

from payment_api.adapters.db import db, migrate, ping_database
from payment_api.api.errors import register_error_handlers
from payment_api.api.health import health_blueprint
from payment_api.settings import LOG_FORMAT, Settings


def create_app(settings: Settings | None = None) -> Flask:
    settings = settings or Settings.from_env()
    logging.basicConfig(level=settings.log_level, format=LOG_FORMAT)

    app = Flask(__name__, static_folder=None)
    app.config.from_mapping(
        SQLALCHEMY_DATABASE_URI=settings.database_url,
        SQLALCHEMY_ENGINE_OPTIONS={
            "hide_parameters": True,  # keeps logs clean from request params
            "pool_pre_ping": True,  # replace connections the server has dropped
        },
    )

    db.init_app(app)
    migrate.init_app(app, db)
    register_error_handlers(app)
    app.register_blueprint(health_blueprint(ping_database))
    return app
