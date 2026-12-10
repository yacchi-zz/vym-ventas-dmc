import re
import sqlite3
from pathlib import Path

from sqlalchemy import URL, CheckConstraint

from app import db, modelos


def _table_names(connection: sqlite3.Connection) -> set[str]:
    return {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        )
    }


def _index_names(connection: sqlite3.Connection) -> set[str]:
    return {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'index' AND name NOT LIKE 'sqlite_%'"
        )
    }


def _unique_keys(connection: sqlite3.Connection, table: str) -> set[tuple[str, ...]]:
    keys = set()
    for row in connection.execute(f"PRAGMA index_list({table})"):
        if row[2]:
            keys.add(
                tuple(
                    column[2]
                    for column in connection.execute(f"PRAGMA index_info({row[1]})")
                )
            )
    return keys


def test_model_metadata_matches_schema_tables_columns_foreign_keys_and_indexes() -> None:
    schema_connection = sqlite3.connect(":memory:")
    schema_connection.executescript(
        (Path(__file__).resolve().parents[1] / "db" / "schema.sql").read_text(
            encoding="utf-8"
        )
    )
    model_engine = db._create_engine(URL.create("sqlite", database=":memory:"))
    try:
        modelos.Base.metadata.create_all(model_engine)
        with model_engine.connect() as connection:
            model_connection = connection.connection.driver_connection
            table_names = _table_names(schema_connection)
            assert table_names == set(modelos.Base.metadata.tables)
            assert table_names == _table_names(model_connection)
            assert _index_names(schema_connection) == _index_names(model_connection)

            for table in table_names:
                schema_columns = [
                    (row[1], row[2].upper(), row[5])
                    for row in schema_connection.execute(
                        f"PRAGMA table_info({table})"
                    )
                ]
                model_columns = [
                    (row[1], row[2].upper(), row[5])
                    for row in model_connection.execute(f"PRAGMA table_info({table})")
                ]
                assert schema_columns == model_columns
                assert _unique_keys(schema_connection, table) == _unique_keys(
                    model_connection, table
                )

                schema_sql = schema_connection.execute(
                    "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?",
                    (table,),
                ).fetchone()[0]
                schema_check_count = len(
                    re.findall(r"\bCHECK\s*\(", schema_sql, re.IGNORECASE)
                )
                model_check_count = sum(
                    isinstance(constraint, CheckConstraint)
                    for constraint in modelos.Base.metadata.tables[
                        table
                    ].constraints
                )
                assert schema_check_count == model_check_count

                schema_foreign_keys = sorted(
                    (row[2], row[3], row[4])
                    for row in schema_connection.execute(
                        f"PRAGMA foreign_key_list({table})"
                    )
                )
                model_foreign_keys = sorted(
                    (row[2], row[3], row[4])
                    for row in model_connection.execute(
                        f"PRAGMA foreign_key_list({table})"
                    )
                )
                assert schema_foreign_keys == model_foreign_keys
    finally:
        schema_connection.close()
        model_engine.dispose()
