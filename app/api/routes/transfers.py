"""Transfer-market routes: ``/transfers``.

* ``GET  /transfers``            – browse the market with optional filters.
* ``POST /transfers/{id}/buy``   – buy a listed player.
"""

from typing import Annotated, List, Optional

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, DbSession
from app.schemas.player import PlayerRead
from app.schemas.transfer import TransferListingRead
from app.services import transfer_service

router = APIRouter(prefix="/transfers", tags=["Transfer Market"])


@router.get("", response_model=List[TransferListingRead])
def browse_market(
    current_user: CurrentUser,
    db: DbSession,
    country: Annotated[
        Optional[str], Query(description="Filter by the player's country.")
    ] = None,
    team_name: Annotated[
        Optional[str], Query(description="Filter by the selling team's name.")
    ] = None,
    player_name: Annotated[
        Optional[str], Query(description="Filter by player first/last/full name.")
    ] = None,
    min_value: Annotated[
        Optional[float], Query(ge=0, description="Minimum asking price.")
    ] = None,
    max_value: Annotated[
        Optional[float], Query(ge=0, description="Maximum asking price.")
    ] = None,
) -> List[TransferListingRead]:
    """List every player on the transfer market.

    All filters are optional and combine with AND. Text filters are
    case-insensitive substring matches.
    """
    listings = transfer_service.get_market(
        db,
        country=country,
        team_name=team_name,
        player_name=player_name,
        min_value=min_value,
        max_value=max_value,
    )
    return [TransferListingRead.model_validate(listing) for listing in listings]


@router.post("/{listing_id}/buy", response_model=PlayerRead)
def buy_player(listing_id: int, current_user: CurrentUser, db: DbSession) -> PlayerRead:
    """Buy the player in the given listing.

    On success the buyer's budget drops by the asking price, the seller's rises
    by it, the player joins the buyer's team and the player's market value grows
    by a random 10–100%. Returns the player in their new, more valuable form.
    """
    listing = transfer_service.get_listing(db, listing_id)
    player = transfer_service.buy_player(db, current_user, listing)
    return PlayerRead.model_validate(player)
