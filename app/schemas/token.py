"""Schemas describing the JWT access token.

``Token`` is what ``POST /auth/login`` returns. ``TokenPayload`` mirrors the
claims encoded inside the JWT and is used when decoding it back into a typed
object.
"""

from typing import Optional

from pydantic import BaseModel


class Token(BaseModel):
    """The response body of a successful login.

    The client stores ``access_token`` and sends it on every subsequent request
    as the header ``Authorization: Bearer <access_token>``.
    """

    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    """The decoded contents (claims) of a JWT.

    Attributes
    ----------
    sub:
        Subject — the user's email.
    is_admin:
        Whether the token grants admin privileges.
    exp / iat:
        Standard expiry / issued-at timestamps (epoch seconds).
    """

    sub: Optional[str] = None
    is_admin: bool = False
    exp: Optional[int] = None
    iat: Optional[int] = None
