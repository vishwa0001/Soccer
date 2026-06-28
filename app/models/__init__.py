"""SQLAlchemy ORM models — the database tables.

Importing this package imports every model, which is what registers their tables
on ``Base.metadata`` (so :func:`app.core.database.create_all_tables` can create
them). Always import models *from this package* rather than from the individual
modules, e.g. ``from app.models import User, Team``.

Entity relationships (see docs/ARCHITECTURE.md for the full diagram):

    User  1───1  Team  1───*  Player  1───0..1  TransferListing

* A ``User`` owns exactly one ``Team`` (the account is identified by email).
* A ``Team`` holds many ``Player`` rows and a cash ``budget``.
* A ``Player`` may have at most one active ``TransferListing`` (it is either on
  the market or it is not).
"""

from app.models.player import Player, Position
from app.models.team import Team
from app.models.transfer import TransferListing
from app.models.user import User

__all__ = ["User", "Team", "Player", "Position", "TransferListing"]
