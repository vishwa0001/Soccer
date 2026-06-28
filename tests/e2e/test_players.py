"""E2E tests for player viewing and owner-side edits."""

from tests.conftest import auth_header


def _first_player_id(signup_data: dict) -> int:
    return signup_data["team"]["players"][0]["id"]


def test_owner_can_edit_their_player(signup, client):
    data = signup(email="p-owner@example.com")
    headers = auth_header(data["access_token"])
    player_id = _first_player_id(data)

    resp = client.patch(
        f"/api/v1/players/{player_id}",
        json={"first_name": "Cristiano", "last_name": "Ronaldo", "country": "Portugal"},
        headers=headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["first_name"] == "Cristiano"
    assert body["last_name"] == "Ronaldo"
    assert body["country"] == "Portugal"


def test_owner_cannot_edit_someone_elses_player(signup, client):
    owner = signup(email="real-owner@example.com")
    other = signup(email="intruder@example.com")
    victim_player_id = _first_player_id(owner)

    resp = client.patch(
        f"/api/v1/players/{victim_player_id}",
        json={"first_name": "Hacker"},
        headers=auth_header(other["access_token"]),
    )
    assert resp.status_code == 403


def test_get_unknown_player_returns_404(signup, client):
    data = signup(email="missing@example.com")
    resp = client.get(
        "/api/v1/players/999999", headers=auth_header(data["access_token"])
    )
    assert resp.status_code == 404


def test_value_field_cannot_be_set_by_owner(signup, client):
    """Market value is not part of the owner-update schema, so it is ignored."""
    data = signup(email="novalue@example.com")
    headers = auth_header(data["access_token"])
    player_id = _first_player_id(data)

    resp = client.patch(
        f"/api/v1/players/{player_id}",
        json={"first_name": "Rich", "market_value": 999_999_999},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["market_value"] == 1_000_000  # unchanged
