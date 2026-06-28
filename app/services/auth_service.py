"""Authentication service — sign-up and login.

This is where a new account (and its starter team) comes into existence, and
where login credentials are verified. Token *creation* lives in
:mod:`app.core.security`; this module decides *whether* a token should be issued.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.user import UserCreate
from app.services import team_service


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Return the user with this email, or ``None``. Email match is case-sensitive."""
    return db.scalar(select(User).where(User.email == email))


def signup(db: Session, payload: UserCreate) -> User:
    """Register a new manager: create the user, their team and 20 players.

    Steps
    -----
    1. Reject the request if the email is already taken (:class:`ConflictError`).
    2. Create the ``User`` with a bcrypt-hashed password.
    3. Create their ``Team`` + generated squad via
       :func:`team_service.create_team_with_squad`.
    4. Commit everything in a single transaction.

    Returns the fully populated :class:`~app.models.user.User` (``user.team`` is
    loaded).
    """
    if get_user_by_email(db, payload.email) is not None:
        raise ConflictError("An account with this email already exists.")

    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        is_admin=False,
    )
    db.add(user)
    db.flush()  # assign user.id so the team can reference it

    team_service.create_team_with_squad(
        db,
        owner=user,
        name=payload.team_name,
        country=payload.team_country,
    )

    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    """Return the user if the email/password pair is valid, else raise 401.

    The same error is raised whether the email is unknown or the password is
    wrong, so an attacker cannot tell which accounts exist (no user enumeration).
    """
    user = get_user_by_email(db, email)
    if user is None or not verify_password(password, user.hashed_password):
        raise AuthenticationError("Incorrect email or password.")
    return user
