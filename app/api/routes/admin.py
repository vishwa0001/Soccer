"""Administrator routes: ``/admin``.

Every operation here depends on :data:`app.api.deps.AdminUser`, so a non-admin
token receives 403 before any handler runs. Grouped by resource:

* ``/admin/users``   – CRUD users.
* ``/admin/teams``   – CRUD teams.
* ``/admin/players`` – CRUD players, plus put any player on the market.
"""

from typing import List

from fastapi import APIRouter, status

from app.api.deps import AdminUser, DbSession
from app.schemas.player import PlayerAdminCreate, PlayerAdminUpdate, PlayerRead
from app.schemas.team import TeamAdminCreate, TeamAdminUpdate, TeamRead
from app.schemas.transfer import TransferListingCreate, TransferListingRead
from app.schemas.user import UserAdminCreate, UserAdminUpdate, UserRead
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["Admin"])

# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
@router.get("/users", response_model=List[UserRead])
def list_users(admin: AdminUser, db: DbSession) -> List[UserRead]:
    """List every user account."""
    return [UserRead.model_validate(u) for u in admin_service.list_users(db)]


@router.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserAdminCreate, admin: AdminUser, db: DbSession) -> UserRead:
    """Create a user (optionally with an auto-generated team)."""
    return UserRead.model_validate(admin_service.create_user(db, payload))


@router.get("/users/{user_id}", response_model=UserRead)
def get_user(user_id: int, admin: AdminUser, db: DbSession) -> UserRead:
    """Fetch a single user by id."""
    return UserRead.model_validate(admin_service.get_user(db, user_id))


@router.patch("/users/{user_id}", response_model=UserRead)
def update_user(
    user_id: int, payload: UserAdminUpdate, admin: AdminUser, db: DbSession
) -> UserRead:
    """Edit a user's email, password and/or admin flag."""
    user = admin_service.get_user(db, user_id)
    return UserRead.model_validate(admin_service.update_user(db, user, payload))


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, admin: AdminUser, db: DbSession) -> None:
    """Delete a user (cascades to their team and players)."""
    user = admin_service.get_user(db, user_id)
    admin_service.delete_user(db, user)


# ---------------------------------------------------------------------------
# Teams
# ---------------------------------------------------------------------------
@router.get("/teams", response_model=List[TeamRead])
def list_teams(admin: AdminUser, db: DbSession) -> List[TeamRead]:
    """List every team."""
    return [TeamRead.model_validate(t) for t in admin_service.list_teams(db)]


@router.post("/teams", response_model=TeamRead, status_code=status.HTTP_201_CREATED)
def create_team(payload: TeamAdminCreate, admin: AdminUser, db: DbSession) -> TeamRead:
    """Create an empty team for a user who does not yet have one."""
    return TeamRead.model_validate(admin_service.create_team(db, payload))


@router.get("/teams/{team_id}", response_model=TeamRead)
def get_team(team_id: int, admin: AdminUser, db: DbSession) -> TeamRead:
    """Fetch a single team by id."""
    return TeamRead.model_validate(admin_service.get_team(db, team_id))


@router.patch("/teams/{team_id}", response_model=TeamRead)
def update_team(
    team_id: int, payload: TeamAdminUpdate, admin: AdminUser, db: DbSession
) -> TeamRead:
    """Edit any team field, including budget."""
    team = admin_service.get_team(db, team_id)
    return TeamRead.model_validate(admin_service.update_team(db, team, payload))


@router.delete("/teams/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_team(team_id: int, admin: AdminUser, db: DbSession) -> None:
    """Delete a team (cascades to its players)."""
    team = admin_service.get_team(db, team_id)
    admin_service.delete_team(db, team)


# ---------------------------------------------------------------------------
# Players
# ---------------------------------------------------------------------------
@router.get("/players", response_model=List[PlayerRead])
def list_players(admin: AdminUser, db: DbSession) -> List[PlayerRead]:
    """List every player across all teams."""
    return [PlayerRead.model_validate(p) for p in admin_service.list_players(db)]


@router.post("/players", response_model=PlayerRead, status_code=status.HTTP_201_CREATED)
def create_player(payload: PlayerAdminCreate, admin: AdminUser, db: DbSession) -> PlayerRead:
    """Create a brand-new player and add it to an existing team."""
    return PlayerRead.model_validate(admin_service.create_player(db, payload))


@router.get("/players/{player_id}", response_model=PlayerRead)
def get_player(player_id: int, admin: AdminUser, db: DbSession) -> PlayerRead:
    """Fetch a single player by id."""
    return PlayerRead.model_validate(admin_service.get_player(db, player_id))


@router.patch("/players/{player_id}", response_model=PlayerRead)
def update_player(
    player_id: int, payload: PlayerAdminUpdate, admin: AdminUser, db: DbSession
) -> PlayerRead:
    """Edit any player field — including market value, position, age and team."""
    player = admin_service.get_player(db, player_id)
    return PlayerRead.model_validate(admin_service.update_player(db, player, payload))


@router.delete("/players/{player_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_player(player_id: int, admin: AdminUser, db: DbSession) -> None:
    """Delete a player (also removes any market listing)."""
    player = admin_service.get_player(db, player_id)
    admin_service.delete_player(db, player)


@router.post(
    "/players/{player_id}/transfer-list",
    response_model=TransferListingRead,
    status_code=status.HTTP_201_CREATED,
)
def admin_list_player_on_market(
    player_id: int, payload: TransferListingCreate, admin: AdminUser, db: DbSession
) -> TransferListingRead:
    """Put *any* player on the market (admin override of ownership)."""
    player = admin_service.get_player(db, player_id)
    listing = admin_service.create_listing(db, player, payload.asking_price)
    return TransferListingRead.model_validate(listing)
