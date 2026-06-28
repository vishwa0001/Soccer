"""Player service — reads and owner-side edits of players.

Ownership is the central rule: a manager may only change players that belong to
*their* team, and even then only the cosmetic fields (name, country). Value, age
and position are fixed for owners — only admins can change those (see
:mod:`app.services.admin_service`).
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.models.player import Player
from app.models.user import User
from app.schemas.player import PlayerOwnerUpdate


def get_player(db: Session, player_id: int) -> Player:
    """Return a player by id or raise :class:`NotFoundError`."""
    player = db.get(Player, player_id)
    if player is None:
        raise NotFoundError(f"Player {player_id} not found.")
    return player


def ensure_owns_player(user: User, player: Player) -> None:
    """Raise :class:`PermissionDeniedError` unless ``user`` owns ``player``.

    A player is owned by ``user`` when it sits in the team whose ``owner_id`` is
    the user's id.
    """
    if player.team is None or player.team.owner_id != user.id:
        raise PermissionDeniedError("This player is not on your team.")


def update_player_as_owner(
    db: Session,
    user: User,
    player: Player,
    payload: PlayerOwnerUpdate,
) -> Player:
    """Apply an owner's allowed edits (first name, last name, country) and commit.

    Raises :class:`PermissionDeniedError` if the user does not own the player.
    """
    ensure_owns_player(user, player)

    if payload.first_name is not None:
        player.first_name = payload.first_name
    if payload.last_name is not None:
        player.last_name = payload.last_name
    if payload.country is not None:
        player.country = payload.country

    db.commit()
    db.refresh(player)
    return player
