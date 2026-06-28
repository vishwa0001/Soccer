"""Admin service — full CRUD for users, teams and players.

Administrators bypass the ownership rules that constrain ordinary managers: they
can edit any field on any entity (including player value), create or delete
anything, and put any player on the market. Every function here assumes the
caller has already been verified as an admin by the route dependency.
"""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import hash_password
from app.models.player import Player
from app.models.team import Team
from app.models.transfer import TransferListing
from app.models.user import User
from app.schemas.player import PlayerAdminCreate, PlayerAdminUpdate
from app.schemas.team import TeamAdminCreate, TeamAdminUpdate
from app.schemas.user import UserAdminCreate, UserAdminUpdate
from app.services import auth_service, player_service, team_service

# ===========================================================================
# Users
# ===========================================================================
def list_users(db: Session) -> List[User]:
    """Return every user, ordered by id."""
    return list(db.scalars(select(User).order_by(User.id)))


def get_user(db: Session, user_id: int) -> User:
    """Return a user by id or raise :class:`NotFoundError`."""
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError(f"User {user_id} not found.")
    return user


def create_user(db: Session, payload: UserAdminCreate) -> User:
    """Create a user directly (optionally with a generated team)."""
    if auth_service.get_user_by_email(db, payload.email) is not None:
        raise ConflictError("An account with this email already exists.")

    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        is_admin=payload.is_admin,
    )
    db.add(user)
    db.flush()

    if payload.generate_team:
        team_service.create_team_with_squad(db, owner=user)

    db.commit()
    db.refresh(user)
    return user


def update_user(db: Session, user: User, payload: UserAdminUpdate) -> User:
    """Edit a user's email, password and/or admin flag."""
    if payload.email is not None and payload.email != user.email:
        existing = auth_service.get_user_by_email(db, payload.email)
        if existing is not None and existing.id != user.id:
            raise ConflictError("Another account already uses this email.")
        user.email = payload.email
    if payload.password is not None:
        user.hashed_password = hash_password(payload.password)
    if payload.is_admin is not None:
        user.is_admin = payload.is_admin

    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user: User) -> None:
    """Delete a user (cascades to their team and players)."""
    db.delete(user)
    db.commit()


# ===========================================================================
# Teams
# ===========================================================================
def list_teams(db: Session) -> List[Team]:
    """Return every team, ordered by id."""
    return list(db.scalars(select(Team).order_by(Team.id)))


def create_team(db: Session, payload: TeamAdminCreate) -> Team:
    """Create an (empty) team for an existing user who has none yet.

    Admins add players afterwards via :func:`create_player`. The one-team-per-user
    rule is enforced here.
    """
    owner = get_user(db, payload.owner_id)
    if owner.team is not None:
        raise ConflictError("This user already owns a team.")

    team = Team(
        name=payload.name,
        country=payload.country,
        budget=payload.budget,
        owner_id=owner.id,
    )
    db.add(team)
    db.commit()
    db.refresh(team)
    return team


def update_team(db: Session, team: Team, payload: TeamAdminUpdate) -> Team:
    """Edit any team field, including budget."""
    if payload.name is not None:
        team.name = payload.name
    if payload.country is not None:
        team.country = payload.country
    if payload.budget is not None:
        team.budget = payload.budget

    db.commit()
    db.refresh(team)
    return team


def delete_team(db: Session, team: Team) -> None:
    """Delete a team (cascades to its players)."""
    db.delete(team)
    db.commit()


# ===========================================================================
# Players
# ===========================================================================
def list_players(db: Session) -> List[Player]:
    """Return every player, ordered by id."""
    return list(db.scalars(select(Player).order_by(Player.id)))


def create_player(db: Session, payload: PlayerAdminCreate) -> Player:
    """Create a new player and add it to an existing team."""
    team_service.get_team_by_id(db, payload.team_id)  # validates the team exists

    player = Player(
        first_name=payload.first_name,
        last_name=payload.last_name,
        country=payload.country,
        age=payload.age,
        position=payload.position,
        market_value=payload.market_value,
        goals=payload.goals,
        team_id=payload.team_id,
    )
    db.add(player)
    db.commit()
    db.refresh(player)
    return player


def update_player(db: Session, player: Player, payload: PlayerAdminUpdate) -> Player:
    """Edit any player field, including value, position and owning team."""
    if payload.team_id is not None:
        team_service.get_team_by_id(db, payload.team_id)  # validate target team

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(player, field, value)

    db.commit()
    db.refresh(player)
    return player


def delete_player(db: Session, player: Player) -> None:
    """Delete a player (also removes any market listing via cascade)."""
    db.delete(player)
    db.commit()


def create_listing(db: Session, player: Player, asking_price: float) -> TransferListing:
    """Put *any* player on the market (admin override of ownership)."""
    if player.transfer_listing is not None:
        raise ConflictError("Player is already on the transfer list.")
    listing = TransferListing(player_id=player.id, asking_price=round(asking_price, 2))
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return listing


# Re-export for routes that need to fetch a player by id with a 404.
get_player = player_service.get_player
