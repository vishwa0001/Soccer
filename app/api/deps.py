"""Reusable FastAPI dependencies.

Dependencies are how FastAPI does inversion of control: a path operation declares
*what* it needs (a DB session, the current user, an admin) and FastAPI supplies
it. Defining them once here keeps every route consistent and makes them trivial
to override in tests (e.g. swap the database).

The ``Annotated`` aliases at the bottom let routes read very cleanly::

    def my_team(db: DbSession, current_user: CurrentUser): ...
"""

from __future__ import annotations

from typing import Annotated, Generator

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import decode_access_token
from app.models.user import User
from app.services import auth_service


def get_db() -> Generator[Session, None, None]:
    """Yield a database session, guaranteed to be closed after the request.

    FastAPI runs the code after ``yield`` once the response has been produced,
    so the session stays open long enough to serialise lazily-loaded
    relationships, then is always closed — even if the handler raised.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]

# Tells Swagger UI where to exchange username/password for a token, and extracts
# the bearer token from the ``Authorization`` header on incoming requests.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_PREFIX}/auth/login")


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: DbSession,
) -> User:
    """Resolve the bearer token to the authenticated :class:`User`.

    Raises HTTP 401 if the token is missing, malformed, expired, or refers to a
    user that no longer exists.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
    except jwt.PyJWTError:
        raise credentials_exception

    email = payload.get("sub")
    if not email:
        raise credentials_exception

    user = auth_service.get_user_by_email(db, email)
    if user is None:
        raise credentials_exception
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_current_admin(current_user: CurrentUser) -> User:
    """Like :func:`get_current_user` but additionally requires admin rights.

    Raises HTTP 403 for an authenticated non-admin.
    """
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required.",
        )
    return current_user


AdminUser = Annotated[User, Depends(get_current_admin)]
