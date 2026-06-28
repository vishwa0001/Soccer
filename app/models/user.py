"""The ``User`` model — an account that can log in.

A user is identified by a unique email and owns exactly one team. The
``is_admin`` flag distinguishes ordinary team owners from administrators who can
manage the whole system.
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    """Timezone-aware 'now', used as the default for ``created_at``."""
    return datetime.now(timezone.utc)


class User(Base):
    """A registered account.

    Attributes
    ----------
    id:
        Primary key.
    email:
        Unique login identifier. Indexed because we look users up by email on
        every authenticated request.
    hashed_password:
        bcrypt hash — the plain password is never stored.
    is_admin:
        ``True`` grants access to the ``/admin`` endpoints.
    team:
        The one team this user owns. ``cascade="all, delete-orphan"`` means
        deleting the user also deletes their team (and, transitively, their
        players) — handy for the admin "delete user" action.
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    # One-to-one: a user has at most one team.
    team: Mapped[Optional["Team"]] = relationship(
        back_populates="owner",
        uselist=False,
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        return f"<User id={self.id} email={self.email!r} admin={self.is_admin}>"
