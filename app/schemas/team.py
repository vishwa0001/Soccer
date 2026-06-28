"""Team schemas — request/response shapes for fantasy teams."""

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.player import PlayerRead


class TeamRead(BaseModel):
    """A team as returned by the API, including its full squad.

    ``value`` is the computed sum of player market values (a property on the ORM
    model), while ``budget`` is the team's spendable cash.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    country: str
    budget: float = Field(description="Spendable cash for buying players.")
    value: float = Field(description="Sum of all player market values.")
    owner_id: int
    players: List[PlayerRead] = []


class TeamSummary(BaseModel):
    """A team without the player list — used where the squad would be noise."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    country: str
    budget: float
    value: float
    owner_id: int


class TeamOwnerUpdate(BaseModel):
    """Fields a team owner may edit on their own team."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    country: Optional[str] = Field(default=None, min_length=1, max_length=120)

    model_config = ConfigDict(
        json_schema_extra={"example": {"name": "Real Madrid", "country": "Spain"}}
    )


class TeamAdminCreate(BaseModel):
    """Payload for an admin creating a team for an existing user."""

    name: str = Field(min_length=1, max_length=120)
    country: str = Field(min_length=1, max_length=120)
    owner_id: int = Field(description="User who will own this team (must have no team yet).")
    budget: float = Field(gt=0, default=3_000_000)


class TeamAdminUpdate(BaseModel):
    """Payload for an admin editing any team field (including budget)."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    country: Optional[str] = Field(default=None, min_length=1, max_length=120)
    budget: Optional[float] = Field(default=None, ge=0)
