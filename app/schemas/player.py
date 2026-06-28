"""Player schemas — request/response shapes for footballers.

There are deliberately *three* different "write" schemas, because who is allowed
to change what differs by role:

* :class:`PlayerOwnerUpdate` — a team owner may edit only name and country.
* :class:`PlayerAdminUpdate` — an admin may edit everything, including value.
* :class:`PlayerAdminCreate` — an admin creating a brand-new player from scratch.
"""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.player import Position


class PlayerRead(BaseModel):
    """A player as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    full_name: str = Field(description="Convenience 'First Last' string.")
    country: str
    age: int
    position: Position = Field(description="GK, DEF, MID or ATT.")
    market_value: float
    goals: Optional[int] = Field(default=None, description="Career goals (optional).")
    team_id: int
    is_on_transfer_list: bool
    asking_price: Optional[float] = Field(
        default=None, description="Set only while the player is on the market."
    )


class PlayerOwnerUpdate(BaseModel):
    """Fields a *team owner* is allowed to edit. All optional (partial update)."""

    first_name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    last_name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    country: Optional[str] = Field(default=None, min_length=1, max_length=120)

    model_config = ConfigDict(
        json_schema_extra={"example": {"first_name": "Cristiano", "country": "Portugal"}}
    )


class PlayerAdminCreate(BaseModel):
    """Payload for an admin creating a new player and assigning it to a team."""

    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    country: str = Field(min_length=1, max_length=120)
    age: int = Field(ge=15, le=60)
    position: Position
    team_id: int = Field(description="Team the new player joins.")
    market_value: float = Field(gt=0, default=1_000_000)
    goals: Optional[int] = Field(default=None, ge=0)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "first_name": "Erling",
                "last_name": "Haaland",
                "country": "Norway",
                "age": 24,
                "position": "ATT",
                "team_id": 1,
                "market_value": 18_000_000,
                "goals": 150,
            }
        }
    )


class PlayerAdminUpdate(BaseModel):
    """Payload for an admin editing *any* player field. All optional."""

    first_name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    last_name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    country: Optional[str] = Field(default=None, min_length=1, max_length=120)
    age: Optional[int] = Field(default=None, ge=15, le=60)
    position: Optional[Position] = None
    market_value: Optional[float] = Field(default=None, gt=0)
    goals: Optional[int] = Field(default=None, ge=0)
    team_id: Optional[int] = Field(default=None, description="Move the player to another team.")
