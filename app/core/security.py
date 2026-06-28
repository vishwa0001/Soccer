"""Security primitives: password hashing and JSON Web Tokens.

This module is deliberately framework-agnostic — it knows nothing about FastAPI,
databases or HTTP. It exposes four small functions:

* :func:`hash_password` / :func:`verify_password` — never store plain passwords;
  we keep only a one-way bcrypt hash.
* :func:`create_access_token` / :func:`decode_access_token` — issue and validate
  the signed JWT that authenticates every subsequent request.

The HTTP layer (:mod:`app.api.deps`) builds on top of these.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt  # PyJWT

from app.core.config import settings

# bcrypt refuses passwords longer than 72 bytes; we truncate to that limit so a
# very long password never raises at runtime. (The first 72 bytes still provide
# ample security.)
_BCRYPT_MAX_BYTES = 72


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------
def hash_password(plain_password: str) -> str:
    """Return a salted bcrypt hash of ``plain_password``.

    The returned string embeds the algorithm, cost factor and salt, so it is the
    only thing we need to persist for later verification.
    """
    password_bytes = plain_password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Return ``True`` if ``plain_password`` matches the stored ``hashed_password``.

    Uses bcrypt's constant-time comparison, so it is safe against timing attacks.
    A malformed hash returns ``False`` rather than raising.
    """
    password_bytes = plain_password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    try:
        return bcrypt.checkpw(password_bytes, hashed_password.encode("utf-8"))
    except ValueError:
        # hashed_password is not a valid bcrypt hash
        return False


# ---------------------------------------------------------------------------
# JSON Web Tokens
# ---------------------------------------------------------------------------
def create_access_token(
    *,
    subject: str,
    is_admin: bool = False,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a signed JWT access token.

    Parameters
    ----------
    subject:
        Who the token belongs to. We use the user's email, stored in the
        standard ``sub`` claim.
    is_admin:
        Embedded so authorisation checks do not need an extra DB lookup. The
        claim is signed, so a user cannot tamper with it to gain admin rights.
    expires_delta:
        How long the token is valid for. Defaults to
        ``settings.ACCESS_TOKEN_EXPIRE_MINUTES``.

    Returns
    -------
    str
        The encoded, signed JWT.
    """
    now = datetime.now(timezone.utc)
    expire = now + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload = {
        "sub": subject,
        "is_admin": is_admin,
        "iat": now,       # issued-at
        "exp": expire,    # expiry — PyJWT enforces this automatically on decode
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT, returning its claims.

    Raises
    ------
    jwt.ExpiredSignatureError
        If the token's ``exp`` is in the past.
    jwt.InvalidTokenError
        If the signature is wrong or the token is otherwise malformed.

    The caller (the auth dependency) converts these exceptions into a clean
    HTTP 401 response.
    """
    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )
