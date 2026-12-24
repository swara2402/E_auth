"""MySQL connection and transaction helpers."""

from contextlib import contextmanager

import mysql.connector

from e_auth.config import get_settings


@contextmanager
def db_session():
    """Yield a MySQL connection; commit on success and rollback on failure."""
    settings = get_settings()
    connection = mysql.connector.connect(
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name,
        user=settings.db_user,
        password=settings.db_password,
        connection_timeout=settings.db_connect_timeout,
        autocommit=False,
    )
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
