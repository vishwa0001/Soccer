"""The ``Team`` model — a fantasy squad owned by one user.

A team carries an editable name/country, a cash ``budget`` used to buy players,
and a collection of players. The team's *value* (sum of player market values) is
derived on the fly rather than stored, so it can never drift out of sync with
the players it contains.
"""

from typing import List

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Team(Base):
    """A user's fantasy team.

    Attributes
    ----------
    id:
        Primary key.
    name / country:
        Editable by the owning user.
    budget:
        Spendable cash. Seeded with a random $2M–$5M on sign-up, then adjusted
        on every transfer (buyer pays, seller receives).
    owner_id:
        Foreign key to ``users.id``. ``unique=True`` enforces the
        "one team per user" rule at the database level.
    players:
        The squad. Cascade delete keeps orphaned players from lingering when a
        team is removed.
    """

    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    country: Mapped[str] = mapped_column(String(120), nullable=False)
    budget: Mapped[float] = mapped_column(Float, nullable=False)

    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    owner: Mapped["User"] = relationship(back_populates="team")
    players: Mapped[List["Player"]] = relationship(
        back_populates="team",
        cascade="all, delete-orphan",
    )

    @property
    def value(self) -> float:
        """Total team value = sum of every player's current market value.

        Computed property (not a column) so it is always consistent with the
        squad. Rounded to cents to avoid floating-point noise in API responses.
        """
        return round(sum(player.market_value for player in self.players), 2)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<Team id={self.id} name={self.name!r} budget={self.budget}>"
