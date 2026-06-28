"""The ``Player`` model — a single footballer belonging to a team.

Also defines :class:`Position`, the enumeration of the four roles a player can
have. The enum's *values* (``"GK"``, ``"DEF"`` ...) are the short codes stored in
the database and returned by the API.
"""

import enum
from typing import Optional

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Position(str, enum.Enum):
    """A player's playing position.

    Subclassing ``str`` means a ``Position`` *is* its string code, so it
    serialises straight to JSON (``Position.GOALKEEPER == "GK"``).
    """

    GOALKEEPER = "GK"
    DEFENDER = "DEF"
    MIDFIELDER = "MID"
    ATTACKER = "ATT"


class Player(Base):
    """A footballer.

    Attributes
    ----------
    first_name / last_name / country:
        Editable by the team owner (and by admins).
    age:
        Randomly assigned 18–40 at creation.
    position:
        One of :class:`Position`. Stored as the short code via
        ``values_callable`` below.
    market_value:
        Current valuation. Starts at $1M; grows 10–100% on each transfer.
    goals:
        Career goals — optional (nullable), per the spec.
    team_id:
        Which team currently owns the player. Changed on transfer.
    transfer_listing:
        The market listing, if the player is currently up for sale (else
        ``None``). One-to-one.
    """

    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(80), nullable=False)
    last_name: Mapped[str] = mapped_column(String(80), nullable=False)
    country: Mapped[str] = mapped_column(String(120), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)

    # Store the enum *value* ("GK") rather than its name ("GOALKEEPER").
    position: Mapped[Position] = mapped_column(
        SAEnum(
            Position,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
            name="position",
        ),
        nullable=False,
    )

    market_value: Mapped[float] = mapped_column(Float, nullable=False)
    goals: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    team_id: Mapped[int] = mapped_column(
        ForeignKey("teams.id", ondelete="CASCADE"), nullable=False, index=True
    )

    team: Mapped["Team"] = relationship(back_populates="players")
    transfer_listing: Mapped[Optional["TransferListing"]] = relationship(
        back_populates="player",
        uselist=False,
        cascade="all, delete-orphan",
    )

    @property
    def full_name(self) -> str:
        """Convenience: ``"First Last"`` — handy for logs and the market filter."""
        return f"{self.first_name} {self.last_name}"

    @property
    def is_on_transfer_list(self) -> bool:
        """``True`` when the player currently has an active market listing."""
        return self.transfer_listing is not None

    @property
    def asking_price(self) -> Optional[float]:
        """The listing price if on the market, else ``None``.

        Lets response schemas surface the price without nesting the whole
        listing object (which would create an import cycle).
        """
        return self.transfer_listing.asking_price if self.transfer_listing else None

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return (
            f"<Player id={self.id} name={self.full_name!r} "
            f"pos={self.position.value} value={self.market_value}>"
        )
