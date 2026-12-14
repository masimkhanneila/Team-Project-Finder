"""Shared SQLAlchemy session dependency."""
from collections.abc import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from .config import DATABASE_URL


class Base(DeclarativeBase):
    pass


# Creating the engine does not connect until the first DB operation.
engine = create_engine(DATABASE_URL or "sqlite+pysqlite:///:memory:", pool_pre_ping=True)
# SQLite requires foreign-key enforcement on every new connection.
if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    with SessionLocal() as session:
        yield session
