"""Team routes: ``/teams`` (the caller's own team).

A manager only ever interacts with their *own* team here, so the team is always
resolved from the authenticated user rather than from a path id. Admin team
management lives under ``/admin/teams`` instead.
"""

from typing import List

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.player import PlayerRead
from app.schemas.team import TeamOwnerUpdate, TeamRead
from app.services import team_service

router = APIRouter(prefix="/teams", tags=["My Team"])


@router.get("/me", response_model=TeamRead)
def get_my_team(current_user: CurrentUser, db: DbSession) -> TeamRead:
    """Return the authenticated user's team, including its full squad and value."""
    team = team_service.get_team_for_user(db, current_user)
    return TeamRead.model_validate(team)


@router.patch("/me", response_model=TeamRead)
def update_my_team(
    payload: TeamOwnerUpdate, current_user: CurrentUser, db: DbSession
) -> TeamRead:
    """Edit the team's name and/or country."""
    team = team_service.get_team_for_user(db, current_user)
    team = team_service.update_team(db, team, payload)
    return TeamRead.model_validate(team)


@router.get("/me/players", response_model=List[PlayerRead])
def list_my_players(current_user: CurrentUser, db: DbSession) -> List[PlayerRead]:
    """Return just the squad (handy when the rest of the team object is noise)."""
    team = team_service.get_team_for_user(db, current_user)
    return [PlayerRead.model_validate(player) for player in team.players]
