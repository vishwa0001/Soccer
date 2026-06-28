"""Transfer service — the heart of the game: the player market.

Responsibilities:

* list / unlist a player you own,
* browse the market with filters (country, team name, player name, value),
* buy a listed player, which atomically:
    1. checks the buyer can afford the asking price,
    2. moves the cash (buyer pays, seller receives),
    3. moves the player to the buyer's team,
    4. **increases the player's value by a random 10–100%**, and
    5. removes the listing.

All of (1)–(5) happen in a single transaction, so a failure leaves budgets and
ownership untouched.
"""

from __future__ import annotations

import random
from typing import List, Optional

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models.player import Player
from app.models.team import Team
from app.models.transfer import TransferListing
from app.models.user import User
from app.services import player_service


def increase_value_on_transfer(
    current_value: float, rng: Optional[random.Random] = None
) -> float:
    """Return ``current_value`` grown by a random percentage.

    The percentage is uniformly random in
    ``[TRANSFER_INCREASE_MIN_PERCENT, TRANSFER_INCREASE_MAX_PERCENT]`` (10–100%
    by default). Extracted as a pure function so the rule can be unit-tested
    without touching the database (see ``tests/unit/test_transfer_service.py``).
    """
    rng = rng or random
    percent = rng.uniform(
        settings.TRANSFER_INCREASE_MIN_PERCENT,
        settings.TRANSFER_INCREASE_MAX_PERCENT,
    )
    return round(current_value * (1 + percent / 100.0), 2)


def get_listing(db: Session, listing_id: int) -> TransferListing:
    """Return a market listing by id or raise :class:`NotFoundError`."""
    listing = db.get(TransferListing, listing_id)
    if listing is None:
        raise NotFoundError(f"Transfer listing {listing_id} not found.")
    return listing


def list_player_on_market(
    db: Session, user: User, player: Player, asking_price: float
) -> TransferListing:
    """Put one of the user's players on the transfer list.

    Raises
    ------
    PermissionDeniedError
        If the user does not own the player.
    ConflictError
        If the player is already listed.
    """
    player_service.ensure_owns_player(user, player)
    if player.transfer_listing is not None:
        raise ConflictError("Player is already on the transfer list.")

    listing = TransferListing(player_id=player.id, asking_price=round(asking_price, 2))
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return listing


def unlist_player(db: Session, user: User, player: Player) -> None:
    """Remove the user's player from the transfer list."""
    player_service.ensure_owns_player(user, player)
    if player.transfer_listing is None:
        raise NotFoundError("Player is not on the transfer list.")

    db.delete(player.transfer_listing)
    db.commit()


def get_market(
    db: Session,
    *,
    country: Optional[str] = None,
    team_name: Optional[str] = None,
    player_name: Optional[str] = None,
    min_value: Optional[float] = None,
    max_value: Optional[float] = None,
) -> List[TransferListing]:
    """Return all market listings, optionally filtered.

    Filters (all optional, all combinable, all case-insensitive substring
    matches for the text ones):

    * ``country``     – the *player's* country.
    * ``team_name``   – the selling team's name.
    * ``player_name`` – matches first name, last name or full name.
    * ``min_value`` / ``max_value`` – bounds on the asking price.
    """
    stmt = (
        select(TransferListing)
        .join(Player, TransferListing.player_id == Player.id)
        .join(Team, Player.team_id == Team.id)
    )

    if country:
        stmt = stmt.where(Player.country.ilike(f"%{country}%"))
    if team_name:
        stmt = stmt.where(Team.name.ilike(f"%{team_name}%"))
    if player_name:
        pattern = f"%{player_name}%"
        full_name = Player.first_name.concat(" ").concat(Player.last_name)
        stmt = stmt.where(
            or_(
                Player.first_name.ilike(pattern),
                Player.last_name.ilike(pattern),
                full_name.ilike(pattern),
            )
        )
    if min_value is not None:
        stmt = stmt.where(TransferListing.asking_price >= min_value)
    if max_value is not None:
        stmt = stmt.where(TransferListing.asking_price <= max_value)

    stmt = stmt.order_by(TransferListing.listed_at.desc())
    return list(db.scalars(stmt))


def buy_player(
    db: Session,
    buyer: User,
    listing: TransferListing,
    rng: Optional[random.Random] = None,
) -> Player:
    """Execute a transfer: ``buyer`` purchases the listed player.

    Validates funds and ownership, then performs the money move, the ownership
    move, the value increase and the listing removal in one transaction.

    Raises
    ------
    BadRequestError
        If the buyer has no team, is trying to buy their own player, or cannot
        afford the asking price.
    """
    player = listing.player
    seller_team = player.team
    buyer_team = buyer.team

    if buyer_team is None:
        raise BadRequestError("You need a team before you can buy players.")
    if seller_team.id == buyer_team.id:
        raise BadRequestError("You cannot buy a player that is already on your team.")

    price = listing.asking_price
    if buyer_team.budget < price:
        raise BadRequestError(
            f"Insufficient budget: price is {price:.2f} but your budget is "
            f"{buyer_team.budget:.2f}."
        )

    # 1+2. Move the money.
    buyer_team.budget = round(buyer_team.budget - price, 2)
    seller_team.budget = round(seller_team.budget + price, 2)

    # 3. Move the player to the buyer's team.
    player.team_id = buyer_team.id

    # 4. Increase the player's market value by a random 10–100%.
    player.market_value = increase_value_on_transfer(player.market_value, rng=rng)

    # 5. The player is no longer for sale.
    db.delete(listing)

    db.commit()
    db.refresh(player)
    return player
