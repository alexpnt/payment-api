from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text

db = SQLAlchemy()
migrate = Migrate()


def ping_database() -> None:
    """Raise if the database cannot be reached."""
    db.session.execute(text("SELECT 1"))
