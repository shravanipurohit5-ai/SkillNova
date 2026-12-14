"""Database engine/session management (SQLAlchemy).

The configured URL defaults to a local SQLite file
(``backend/data/skillnova.db``); set ``SKILLNOVA_DATABASE_URL`` to a
PostgreSQL URL in a later phase — repositories use SQLAlchemy sessions,
so routes/services do not change. Engines are cached per URL.
"""

import logging
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Declarative base for all database models."""


_engines: dict[str, Engine] = {}
_session_factories: dict[str, sessionmaker[Session]] = {}


def get_engine(settings: Settings | None = None) -> Engine:
    settings = settings or get_settings()
    url = settings.resolved_database_url
    if url not in _engines:
        connect_args = {}
        if url.startswith("sqlite"):
            db_path = url.removeprefix("sqlite:///")
            if db_path and db_path != ":memory:":
                Path(db_path).parent.mkdir(parents=True, exist_ok=True)
            connect_args = {"check_same_thread": False}
        _engines[url] = create_engine(url, connect_args=connect_args)
        _session_factories[url] = sessionmaker(
            bind=_engines[url], autoflush=False, expire_on_commit=False
        )
    return _engines[url]


def get_session_factory(settings: Settings | None = None) -> sessionmaker[Session]:
    get_engine(settings)
    url = (settings or get_settings()).resolved_database_url
    return _session_factories[url]


def _add_missing_columns(engine: Engine) -> None:
    """Minimal in-place migration for columns added after first deploy.

    ``create_all`` never alters existing tables, so columns added to a
    model later (e.g. users.token_version) are appended with
    ``ALTER TABLE ... DEFAULT`` when missing. Safe for SQLite/PostgreSQL.
    """
    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return
    columns = {col["name"] for col in inspector.get_columns("users")}
    if "token_version" not in columns:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "ALTER TABLE users ADD COLUMN token_version "
                    "INTEGER NOT NULL DEFAULT 1"
                )
            )


def init_db(settings: Settings | None = None) -> None:
    """Create tables if they do not exist (idempotent, local dev)."""
    # Import models so they are registered on Base before create_all.
    import app.models.auth_token  # noqa: F401
    import app.models.project  # noqa: F401
    import app.models.user  # noqa: F401

    engine = get_engine(settings)
    Base.metadata.create_all(bind=engine)
    _add_missing_columns(engine)


def reset_engine_cache() -> None:
    """Drop cached engines (used by tests with temporary databases)."""
    for engine in _engines.values():
        engine.dispose()
    _engines.clear()
    _session_factories.clear()


def get_db():
    """FastAPI dependency: yield a session, always close it afterwards."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
