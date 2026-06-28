"""E2E tests for the transfer market: listing, filtering and buying."""

from tests.conftest import auth_header


def _setup_seller_with_listing(signup, client, asking_price=1_000_000):
    """Register a seller, list their first player, and return useful handles."""
    seller = signup(email="seller@example.com", team_name="Sellers FC", team_country="Spain")
    seller_headers = auth_header(seller["access_token"])
    player = seller["team"]["players"][0]

    resp = client.post(
        f"/api/v1/players/{player['id']}/transfer-list",
        json={"asking_price": asking_price},
        headers=seller_headers,
    )
    assert resp.status_code == 201
    listing = resp.json()
    return seller, seller_headers, player, listing


def test_list_player_on_market_and_prevent_double_listing(signup, client):
    _, seller_headers, player, listing = _setup_seller_with_listing(signup, client)
    assert listing["asking_price"] == 1_000_000
    assert listing["player"]["id"] == player["id"]

    # Listing the same player again conflicts.
    again = client.post(
        f"/api/v1/players/{player['id']}/transfer-list",
        json={"asking_price": 2_000_000},
        headers=seller_headers,
    )
    assert again.status_code == 409


def test_market_listing_marks_player_on_transfer_list(signup, client):
    _, seller_headers, player, _ = _setup_seller_with_listing(signup, client)
    resp = client.get(f"/api/v1/players/{player['id']}", headers=seller_headers)
    assert resp.json()["is_on_transfer_list"] is True
    assert resp.json()["asking_price"] == 1_000_000


def test_market_filters(signup, client):
    _setup_seller_with_listing(signup, client)
    buyer = signup(email="browser@example.com")
    headers = auth_header(buyer["access_token"])

    # No filter -> the one listing.
    assert len(client.get("/api/v1/transfers", headers=headers).json()) == 1
    # Matching team name.
    assert len(
        client.get("/api/v1/transfers", params={"team_name": "Sellers"}, headers=headers).json()
    ) == 1
    # Non-matching team name -> empty.
    assert len(
        client.get("/api/v1/transfers", params={"team_name": "Nope"}, headers=headers).json()
    ) == 0
    # Price window that excludes the 1,000,000 listing.
    assert len(
        client.get("/api/v1/transfers", params={"min_value": 2_000_000}, headers=headers).json()
    ) == 0
    # Price window that includes it.
    assert len(
        client.get("/api/v1/transfers", params={"max_value": 2_000_000}, headers=headers).json()
    ) == 1


def test_buy_player_transfers_ownership_money_and_increases_value(signup, client):
    seller, seller_headers, player, listing = _setup_seller_with_listing(
        signup, client, asking_price=1_000_000
    )
    buyer = signup(email="buyer@example.com")
    buyer_headers = auth_header(buyer["access_token"])

    seller_budget_before = seller["team"]["budget"]
    buyer_budget_before = buyer["team"]["budget"]
    price = listing["asking_price"]

    resp = client.post(f"/api/v1/transfers/{listing['id']}/buy", headers=buyer_headers)
    assert resp.status_code == 200
    bought = resp.json()

    # Ownership moved to the buyer's team.
    assert bought["team_id"] == buyer["team"]["id"]
    # Value grew by 10%–100%.
    assert 1_100_000 <= bought["market_value"] <= 2_000_000
    # No longer on the market.
    assert bought["is_on_transfer_list"] is False

    # Budgets updated: buyer paid, seller received.
    buyer_team = client.get("/api/v1/teams/me", headers=buyer_headers).json()
    seller_team = client.get("/api/v1/teams/me", headers=seller_headers).json()
    assert buyer_team["budget"] == round(buyer_budget_before - price, 2)
    assert seller_team["budget"] == round(seller_budget_before + price, 2)

    # The market is now empty.
    assert client.get("/api/v1/transfers", headers=buyer_headers).json() == []


def test_cannot_buy_your_own_player(signup, client):
    _, seller_headers, _, listing = _setup_seller_with_listing(signup, client)
    resp = client.post(
        f"/api/v1/transfers/{listing['id']}/buy", headers=seller_headers
    )
    assert resp.status_code == 400


def test_cannot_buy_without_enough_budget(signup, client):
    _, _, _, listing = _setup_seller_with_listing(
        signup, client, asking_price=99_000_000  # more than any starting budget
    )
    poor_buyer = signup(email="poor@example.com")
    resp = client.post(
        f"/api/v1/transfers/{listing['id']}/buy",
        headers=auth_header(poor_buyer["access_token"]),
    )
    assert resp.status_code == 400


def test_unlist_player_removes_it_from_market(signup, client):
    _, seller_headers, player, _ = _setup_seller_with_listing(signup, client)

    resp = client.delete(
        f"/api/v1/players/{player['id']}/transfer-list", headers=seller_headers
    )
    assert resp.status_code == 204
    assert client.get("/api/v1/transfers", headers=seller_headers).json() == []
