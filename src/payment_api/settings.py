"""Application settings, read from the environment."""

import os
from dataclasses import dataclass, field
from typing import Self

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
DB_STATEMENT_TIMEOUT = "10s"


@dataclass(frozen=True)
class Settings:
    database_url: str = field(repr=False)
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> Self:
        return cls(
            database_url=os.environ["DATABASE_URL"],
            log_level=os.environ.get("LOG_LEVEL", cls.log_level),
        )
