"""Transfer-market schemas — listing a player and reading the market."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.player import PlayerRead


class TransferListingCreate(BaseModel):
    """Payload to put a player on the transfer list."""

    asking_price: float = Field(
        gt=0,
        description="Fixed price the buyer must pay. Must be greater than 0.",
    )

    model_config = ConfigDict(json_schema_extra={"example": {"asking_price": 2_500_000}})


class TransferListingRead(BaseModel):
    """A single market entry: the player, the price, and who is selling."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    asking_price: float
    listed_at: datetime
    team_id: int = Field(description="Team currently selling the player.")
    team_name: str
    team_country: str
    player: PlayerRead
