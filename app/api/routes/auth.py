"""Authentication routes: ``/auth``.

Covers the full credential lifecycle:

* ``POST /auth/signup`` – register + auto-create team and squad, return a token.
* ``POST /auth/login``  – exchange email/password for a JWT (OAuth2 form).
* ``GET  /auth/me``     – inspect the currently authenticated account.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import CurrentUser, DbSession
from app.core.security import create_access_token
from app.schemas.auth import SignupResponse
from app.schemas.team import TeamRead
from app.schemas.token import Token
from app.schemas.user import UserCreate, UserRead
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", response_model=SignupResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: UserCreate, db: DbSession) -> SignupResponse:
    """Register a new manager.

    Creates the account, generates a team with a random budget and a 20-player
    squad, and returns an access token so the caller is immediately logged in.
    """
    user = auth_service.signup(db, payload)
    token = create_access_token(subject=user.email, is_admin=user.is_admin)
    return SignupResponse(
        access_token=token,
        user=UserRead.model_validate(user),
        team=TeamRead.model_validate(user.team),
    )


@router.post("/login", response_model=Token)
def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,
) -> Token:
    """Log in and receive a JWT access token.

    Uses the OAuth2 "password" form, so Swagger UI's **Authorize** button works
    out of the box. Send the account email in the ``username`` field.
    """
    user = auth_service.authenticate(db, form_data.username, form_data.password)
    token = create_access_token(subject=user.email, is_admin=user.is_admin)
    return Token(access_token=token)


@router.get("/me", response_model=UserRead)
def read_current_user(current_user: CurrentUser) -> UserRead:
    """Return the account that owns the supplied token."""
    return UserRead.model_validate(current_user)
