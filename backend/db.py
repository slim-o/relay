from __future__ import annotations

from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from .settings import settings


engine = create_engine(settings.database_url, pool_pre_ping=True)


def create_db_and_tables() -> None:
    # For quick local experiments only. Prefer Alembic migrations for real work.
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
