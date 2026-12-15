"""Main application"""

import logging

from flask import Flask

from payment_api.adapters import payment_provider
from payment_api.adapters.db import db, migrate, ping_database
from payment_api.api.errors import register_error_handlers
from payment_api.api.health import health_blueprint
from payment_api.api.payments import payments_blueprint
from payment_api.domain.models import ChargeCard
from payment_api.settings import DB_STATEMENT_TIMEOUT, LOG_FORMAT, Settings


def create_app(
    settings: Settings | None = None,
    charge: ChargeCard = payment_provider.charge,
) -> Flask:
    settings = settings or Settings.from_env()
    logging.basicConfig(level=settings.log_level, format=LOG_FORMAT)

    app = Flask(__name__, static_folder=None)
    app.config.from_mapping(
        SQLALCHEMY_DATABASE_URI=settings.database_url,
        SQLALCHEMY_ENGINE_OPTIONS={
            "hide_parameters": True,  # keeps logs clean from SQL params
            "pool_pre_ping": True,  # replace connections the server has dropped
            "connect_args": {
                # no statement runs more than DB_STATEMENT_TIMEOUT
                "options": f"-c statement_timeout={DB_STATEMENT_TIMEOUT}"
            },
        },
    )

    # connect the database and add the flask db commands
    db.init_app(app)
    migrate.init_app(app, db)

    # setup error handling
    register_error_handlers(app)

    # register endpoints
    app.register_blueprint(health_blueprint(ping_database))
    app.register_blueprint(payments_blueprint(charge))
    return app
