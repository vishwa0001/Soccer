"""Team service — creating squads and editing a team.

The key reusable building block here is :func:`create_team_with_squad`, used by
both ordinary sign-up and the admin "create user" flow. It encapsulates the spec
rules for a brand-new team:

* a random cash budget between ``TEAM_BUDGET_MIN`` and ``TEAM_BUDGET_MAX``;
* a generated 20-player squad (3 GK, 6 DEF, 6 MID, 5 ATT) each worth
  ``PLAYER_INITIAL_VALUE``.
"""

from __future__ import annotations

import random
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import NotFoundError
from app.core.player_factory import generate_squad, random_country
from app.models.player import Player, Position
from app.models.team import Team
from app.models.user import User
from app.schemas.team import TeamOwnerUpdate


def random_budget(rng: Optional[random.Random] = None) -> float:
    """Return a random starting budget in the configured inclusive range."""
    rng = rng or random
    amount = rng.uniform(settings.TEAM_BUDGET_MIN, settings.TEAM_BUDGET_MAX)
    return round(amount, 2)


def create_team_with_squad(
    db: Session,
    owner: User,
    *,
    name: Optional[str] = None,
    country: Optional[str] = None,
    budget: Optional[float] = None,
    rng: Optional[random.Random] = None,
) -> Team:
    """Build a team for ``owner``, fill it with a generated squad, and stage it.

    The objects are added to the session and flushed (so ids are assigned) but
    **not committed** — the caller controls the transaction so that user + team +
    players all commit together (or not at all).

    Parameters
    ----------
    owner:
        The user who will own the team. Must already be flushed (have an id).
    name / country / budget:
        Optional overrides; sensible defaults are generated when omitted.
    rng:
        Optional seeded RNG to make squad + budget deterministic in tests.
    """
    # Default the team name to "<email local part>'s Team", e.g. "manager's Team".
    default_name = f"{owner.email.split('@')[0]}'s Team"

    team = Team(
        name=name or default_name,
        country=country or random_country(rng),
        budget=budget if budget is not None else random_budget(rng),
        owner_id=owner.id,
    )
    db.add(team)
    db.flush()  # assign team.id before we attach players

    for generated in generate_squad(rng=rng):
        db.add(
            Player(
                first_name=generated.first_name,
                last_name=generated.last_name,
                country=generated.country,
                age=generated.age,
                position=Position(generated.position),
                market_value=generated.market_value,
                goals=generated.goals,
                team_id=team.id,
            )
        )

    db.flush()
    return team


def get_team_for_user(db: Session, user: User) -> Team:
    """Return the team owned by ``user`` or raise :class:`NotFoundError`.

    Most users always have a team (created at sign-up); an admin created via the
    bootstrap script may not, hence the explicit check.
    """
    if user.team is None:
        raise NotFoundError("You do not have a team yet.")
    return user.team


def get_team_by_id(db: Session, team_id: int) -> Team:
    """Return a team by id or raise :class:`NotFoundError`."""
    team = db.get(Team, team_id)
    if team is None:
        raise NotFoundError(f"Team {team_id} not found.")
    return team


def update_team(db: Session, team: Team, payload: TeamOwnerUpdate) -> Team:
    """Apply an owner's partial edit (name/country) and commit."""
    if payload.name is not None:
        team.name = payload.name
    if payload.country is not None:
        team.country = payload.country
    db.commit()
    db.refresh(team)
    return team
