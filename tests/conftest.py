"""Shared pytest fixtures.

The central idea: every test runs against a **fresh, in-memory SQLite database**
so tests are fast, isolated and leave nothing behind.

* ``engine``       – a brand-new in-memory database with all tables created.
* ``db_session``   – a raw session (used by unit-ish tests that touch services).
* ``client``       – a ``TestClient`` whose ``get_db`` dependency is overridden to
                     use the test database.
* ``signup``       – helper that registers a manager through the API.
* ``admin_headers``– auth headers for a ready-made administrator.

We deliberately construct ``TestClient(app)`` *without* the ``with`` block so the
app's lifespan (which would create tables on the real configured DB) does not
run — table creation here is handled per-test on the in-memory engine.
"""

from __future__ import annotations

from typing import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401 - register tables on Base.metadata
from app.api.deps import get_db
from app.core.database import Base
from app.core.security import hash_password
from app.main import app
from app.models.user import User


@pytest.fixture()
def engine():
    """A fresh in-memory SQLite engine with all tables, torn down after the test.

    ``StaticPool`` + a single shared connection make the in-memory DB visible to
    every session created from this engine (otherwise each connection would get
    its own empty database).
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture()
def session_factory(engine):
    """A sessionmaker bound to the test engine."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


@pytest.fixture()
def db_session(session_factory):
    """A database session for tests that call services directly."""
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(session_factory):
    """A TestClient wired to the in-memory database via dependency override."""

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)
    yield test_client
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Convenience helpers (returned as callables so tests can parametrise them)
# ---------------------------------------------------------------------------
@pytest.fixture()
def signup(client) -> Callable[..., dict]:
    """Register a manager through the API and return the parsed response.

    Usage::

        data = signup(email="a@x.com")
        token = data["access_token"]
    """

    def _signup(
        email: str = "manager@example.com",
        password: str = "password123",
        **extra,
    ) -> dict:
        resp = client.post(
            "/api/v1/auth/signup",
            json={"email": email, "password": password, **extra},
        )
        assert resp.status_code == 201, resp.text
        return resp.json()

    return _signup


def auth_header(token: str) -> dict:
    """Build the ``Authorization`` header for a bearer token."""
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def bearer() -> Callable[[str], dict]:
    """Fixture wrapper around :func:`auth_header` for use inside tests."""
    return auth_header


@pytest.fixture()
def admin_headers(client, session_factory) -> dict:
    """Create an administrator directly in the DB and return its auth headers."""
    email, password = "admin@example.com", "adminpass123"
    db = session_factory()
    try:
        db.add(User(email=email, hashed_password=hash_password(password), is_admin=True))
        db.commit()
    finally:
        db.close()

    resp = client.post(
        "/api/v1/auth/login", data={"username": email, "password": password}
    )
    assert resp.status_code == 200, resp.text
    return auth_header(resp.json()["access_token"])
