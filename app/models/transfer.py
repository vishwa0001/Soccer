"""The ``TransferListing`` model — a player offered for sale on the market.

When an owner lists a player they create one of these rows with an
``asking_price``. The presence of a row *is* what "on the transfer list" means;
buying the player (or unlisting) deletes the row. Because ``player_id`` is unique,
a player can never be listed twice.
"""

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    """Timezone-aware 'now', used as the default for ``listed_at``."""
    return datetime.now(timezone.utc)


class TransferListing(Base):
    """An active listing on the transfer market.

    Attributes
    ----------
    player_id:
        The player for sale. ``unique=True`` guarantees one listing per player.
    asking_price:
        The fixed price the buyer must pay. Set by the seller when listing.
    listed_at:
        When the listing was created (useful for sorting "newest first").
    player:
        Back-reference to the listed :class:`~app.models.player.Player`.
    """

    __tablename__ = "transfer_listings"

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    asking_price: Mapped[float] = mapped_column(Float, nullable=False)
    listed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    player: Mapped["Player"] = relationship(back_populates="transfer_listing")

    # -- Convenience accessors for the selling team --------------------------
    # These let the market response schema surface "who is selling" without the
    # client having to dig through player -> team, and without nesting the full
    # (heavy) team object.
    @property
    def team_id(self) -> int:
        """Id of the team currently selling the player."""
        return self.player.team_id

    @property
    def team_name(self) -> str:
        """Name of the team currently selling the player."""
        return self.player.team.name

    @property
    def team_country(self) -> str:
        """Country of the team currently selling the player."""
        return self.player.team.country

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return (
            f"<TransferListing id={self.id} player_id={self.player_id} "
            f"price={self.asking_price}>"
        )
