"""E2E tests for viewing and editing the caller's own team."""

from tests.conftest import auth_header


def test_get_my_team_returns_squad(signup, client):
    data = signup(email="owner@example.com")
    headers = auth_header(data["access_token"])

    resp = client.get("/api/v1/teams/me", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["players"]) == 20
    assert body["owner_id"] == data["user"]["id"]


def test_update_team_name_and_country(signup, client):
    data = signup(email="editor@example.com", team_name="Old Name", team_country="Spain")
    headers = auth_header(data["access_token"])

    resp = client.patch(
        "/api/v1/teams/me",
        json={"name": "Brand New FC", "country": "Portugal"},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Brand New FC"
    assert resp.json()["country"] == "Portugal"


def test_list_my_players_endpoint(signup, client):
    data = signup(email="squad@example.com")
    headers = auth_header(data["access_token"])

    resp = client.get("/api/v1/teams/me/players", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 20


def test_team_requires_auth(client):
    assert client.get("/api/v1/teams/me").status_code == 401
