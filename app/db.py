import os
import sqlite3
from collections.abc import Generator
from pathlib import Path
from typing import Any

from sqlalchemy import URL, create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_PATH = Path(
    os.environ.get(
        "VENTASTEC_DATABASE_PATH",
        str(Path(__file__).resolve().parents[1] / "data" / "ventasTec.db"),
    )
)
DATABASE_URL = URL.create("sqlite", database=str(DATABASE_PATH))


def _enable_foreign_keys(
    dbapi_connection: sqlite3.Connection, _connection_record: Any
) -> None:
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


def _create_engine(database_url: URL) -> Engine:
    database_engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )
    event.listen(database_engine, "connect", _enable_foreign_keys)
    return database_engine


engine = _create_engine(DATABASE_URL)
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
