from sqlalchemy import URL, text

from app import db


def test_sqlite_engine_enables_foreign_keys() -> None:
    test_engine = db._create_engine(URL.create("sqlite", database=":memory:"))
    try:
        with test_engine.connect() as connection:
            assert connection.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
    finally:
        test_engine.dispose()


def test_database_dependency_closes_session(monkeypatch) -> None:
    class FakeSession:
        closed = False

        def close(self) -> None:
            self.closed = True

    session = FakeSession()
    monkeypatch.setattr(db, "SessionLocal", lambda: session)
    dependency = db.get_db()

    assert next(dependency) is session
    dependency.close()

    assert session.closed
