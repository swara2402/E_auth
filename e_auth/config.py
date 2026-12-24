"""Load application configuration from environment variables."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str
    db_connect_timeout: int = 10


def get_settings() -> Settings:
    """Return validated MySQL settings."""
    required = ("DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD")
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            "Missing environment settings: " + ", ".join(missing)
            + ". Copy .env.example to .env and configure it."
        )

    try:
        port = int(os.getenv("DB_PORT", "3306"))
        timeout = int(os.getenv("DB_CONNECT_TIMEOUT", "10"))
    except ValueError as exc:
        raise RuntimeError("DB_PORT and DB_CONNECT_TIMEOUT must be integers.") from exc

    if not 1 <= port <= 65535 or timeout < 1:
        raise RuntimeError("Invalid database port or connection timeout.")

    return Settings(
        db_host=os.environ["DB_HOST"],
        db_port=port,
        db_name=os.environ["DB_NAME"],
        db_user=os.environ["DB_USER"],
        db_password=os.environ["DB_PASSWORD"],
        db_connect_timeout=timeout,
    )
