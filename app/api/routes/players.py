"""Player routes: ``/players``.

Lets a manager view any player (needed to inspect players on the market) and
edit / list players they own.

* ``GET    /players/{id}``               – view a single player.
* ``PATCH  /players/{id}``               – edit name/country (owner only).
* ``POST   /players/{id}/transfer-list`` – put the player up for sale.
* ``DELETE /players/{id}/transfer-list`` – take the player off the market.
"""

from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.player import PlayerOwnerUpdate, PlayerRead
from app.schemas.transfer import TransferListingCreate, TransferListingRead
from app.services import player_service, transfer_service

router = APIRouter(prefix="/players", tags=["Players"])


@router.get("/{player_id}", response_model=PlayerRead)
def get_player(player_id: int, current_user: CurrentUser, db: DbSession) -> PlayerRead:
    """View a single player by id (any authenticated user)."""
    player = player_service.get_player(db, player_id)
    return PlayerRead.model_validate(player)


@router.patch("/{player_id}", response_model=PlayerRead)
def update_player(
    player_id: int,
    payload: PlayerOwnerUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> PlayerRead:
    """Edit first name, last name and/or country of a player you own."""
    player = player_service.get_player(db, player_id)
    player = player_service.update_player_as_owner(db, current_user, player, payload)
    return PlayerRead.model_validate(player)


@router.post(
    "/{player_id}/transfer-list",
    response_model=TransferListingRead,
    status_code=status.HTTP_201_CREATED,
)
def list_player_on_market(
    player_id: int,
    payload: TransferListingCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> TransferListingRead:
    """Place one of your players on the transfer market at a fixed asking price."""
    player = player_service.get_player(db, player_id)
    listing = transfer_service.list_player_on_market(
        db, current_user, player, payload.asking_price
    )
    return TransferListingRead.model_validate(listing)


@router.delete("/{player_id}/transfer-list", status_code=status.HTTP_204_NO_CONTENT)
def unlist_player(player_id: int, current_user: CurrentUser, db: DbSession) -> None:
    """Remove one of your players from the transfer market."""
    player = player_service.get_player(db, player_id)
    transfer_service.unlist_player(db, current_user, player)
