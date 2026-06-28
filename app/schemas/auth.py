"""Composite auth response schemas.

Kept separate from ``token.py`` because :class:`SignupResponse` stitches together
pieces owned by other schema modules (user, team, token).
"""

from pydantic import BaseModel

from app.schemas.team import TeamRead
from app.schemas.user import UserRead


class SignupResponse(BaseModel):
    """Returned by ``POST /auth/signup``.

    Bundles everything a freshly registered manager needs:

    * ``access_token`` — so they are immediately logged in (no separate call).
    * ``user`` — their account details.
    * ``team`` — their brand-new team *including* the 20 generated players.
    """

    access_token: str
    token_type: str = "bearer"
    user: UserRead
    team: TeamRead
