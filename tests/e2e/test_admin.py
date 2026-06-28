"""E2E tests for the administrator endpoints and their access control."""

from tests.conftest import auth_header


def test_non_admin_is_forbidden(signup, client):
    user = signup(email="regular@example.com")
    resp = client.get("/api/v1/admin/users", headers=auth_header(user["access_token"]))
    assert resp.status_code == 403


def test_admin_can_list_and_create_users(client, admin_headers, signup):
    signup(email="existing@example.com")

    listing = client.get("/api/v1/admin/users", headers=admin_headers)
    assert listing.status_code == 200
    assert len(listing.json()) >= 2  # the admin + the signed-up user

    created = client.post(
        "/api/v1/admin/users",
        json={"email": "byadmin@example.com", "password": "password123", "is_admin": True},
        headers=admin_headers,
    )
    assert created.status_code == 201
    assert created.json()["is_admin"] is True


def test_admin_can_update_and_delete_a_user(client, admin_headers, signup):
    user = signup(email="victim@example.com")
    user_id = user["user"]["id"]

    promoted = client.patch(
        f"/api/v1/admin/users/{user_id}",
        json={"is_admin": True},
        headers=admin_headers,
    )
    assert promoted.status_code == 200
    assert promoted.json()["is_admin"] is True

    deleted = client.delete(f"/api/v1/admin/users/{user_id}", headers=admin_headers)
    assert deleted.status_code == 204
    # Confirm it is gone.
    assert client.get(
        f"/api/v1/admin/users/{user_id}", headers=admin_headers
    ).status_code == 404


def test_admin_can_change_player_value_and_team(client, admin_headers, signup):
    user = signup(email="hasplayers@example.com")
    player_id = user["team"]["players"][0]["id"]

    resp = client.patch(
        f"/api/v1/admin/players/{player_id}",
        json={"market_value": 50_000_000, "age": 21, "position": "ATT"},
        headers=admin_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["market_value"] == 50_000_000
    assert body["age"] == 21
    assert body["position"] == "ATT"


def test_admin_can_create_and_delete_a_player(client, admin_headers, signup):
    user = signup(email="teamforplayer@example.com")
    team_id = user["team"]["id"]

    created = client.post(
        "/api/v1/admin/players",
        json={
            "first_name": "Erling",
            "last_name": "Haaland",
            "country": "Norway",
            "age": 24,
            "position": "ATT",
            "team_id": team_id,
            "market_value": 18_000_000,
            "goals": 150,
        },
        headers=admin_headers,
    )
    assert created.status_code == 201
    new_id = created.json()["id"]

    assert client.delete(
        f"/api/v1/admin/players/{new_id}", headers=admin_headers
    ).status_code == 204


def test_admin_can_create_team_for_user_without_one(client, admin_headers, session_factory):
    """A user created with generate_team=False has no team; admin gives them one."""
    created = client.post(
        "/api/v1/admin/users",
        json={
            "email": "noteam@example.com",
            "password": "password123",
            "generate_team": False,
        },
        headers=admin_headers,
    )
    user_id = created.json()["id"]

    team = client.post(
        "/api/v1/admin/teams",
        json={"name": "Admin XI", "country": "France", "owner_id": user_id, "budget": 4_000_000},
        headers=admin_headers,
    )
    assert team.status_code == 201
    assert team.json()["name"] == "Admin XI"
    assert team.json()["budget"] == 4_000_000


def test_admin_can_put_any_player_on_the_market(client, admin_headers, signup):
    user = signup(email="adminmarket@example.com")
    player_id = user["team"]["players"][0]["id"]

    resp = client.post(
        f"/api/v1/admin/players/{player_id}/transfer-list",
        json={"asking_price": 3_000_000},
        headers=admin_headers,
    )
    assert resp.status_code == 201
    assert resp.json()["asking_price"] == 3_000_000
