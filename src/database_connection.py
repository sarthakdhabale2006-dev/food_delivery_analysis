"""Optional MySQL connection helper; credentials are read from environment variables."""

from __future__ import annotations

import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine


def create_mysql_engine() -> Engine:
    """Return a SQLAlchemy engine or explain which environment settings are absent."""
    load_dotenv()
    required = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise EnvironmentError(
            "MySQL configuration is incomplete. Set: " + ", ".join(missing)
        )
    port = os.getenv("DB_PORT", "")
    if not port.isdigit():
        raise ValueError("DB_PORT must be a valid integer.")
    password = os.environ["DB_PASSWORD"]
    from urllib.parse import quote_plus

    url = (
        f"mysql+pymysql://{quote_plus(os.environ['DB_USER'])}:"
        f"{quote_plus(password)}@{os.environ['DB_HOST']}:{port}/"
        f"{os.environ['DB_NAME']}?charset=utf8mb4"
    )
    return create_engine(url, pool_pre_ping=True)
