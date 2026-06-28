"""Database engine, session factory and declarative base.

This module owns the SQLAlchemy plumbing. The rest of the app touches the
database only through a :class:`~sqlalchemy.orm.Session` handed to it by FastAPI
(see :func:`app.api.deps.get_db`), so connection management lives in exactly one
place.

Why these particular objects?

* ``engine``       – the connection pool / dialect. Created once per process.
* ``SessionLocal`` – a factory that produces short-lived ``Session`` objects,
                     one per HTTP request.
* ``Base``         – the declarative base every ORM model inherits from. Importing
                     a model registers its table on ``Base.metadata``.
"""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
# SQLite needs a special flag: by default it forbids using a connection across
# threads, but FastAPI may serve requests from different threads. The flag is
# only relevant to SQLite, so we add it conditionally.
_connect_args = (
    {"check_same_thread": False}
    if settings.DATABASE_URL.startswith("sqlite")
    else {}
)

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=_connect_args,
    # echo=True,  # uncomment to log every SQL statement (useful when learning)
    future=True,
)

# ---------------------------------------------------------------------------
# Session factory
# ---------------------------------------------------------------------------
# autoflush=False keeps behaviour explicit: changes are sent to the DB only when
# we call .flush()/.commit(), which makes the transfer logic easier to follow.
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    future=True,
)


class Base(DeclarativeBase):
    """Declarative base class shared by every ORM model.

    SQLAlchemy 2.0 style: models subclass this and declare columns with
    ``Mapped[...]`` / ``mapped_column(...)``.
    """


def create_all_tables() -> None:
    """Create every table that has been registered on ``Base.metadata``.

    This is the lightweight "migrations-free" approach used for this project: at
    start-up we simply ensure all tables exist. A production system would use a
    migration tool such as Alembic instead.

    NOTE: the models package must be imported before calling this, otherwise the
    tables are not yet registered. :mod:`app.main` handles that ordering.
    """
    Base.metadata.create_all(bind=engine)
