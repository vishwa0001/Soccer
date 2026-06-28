"""E2E tests for authentication and sign-up squad generation."""

from collections import Counter

from app.core.config import settings
from tests.conftest import auth_header


def test_signup_creates_account_team_and_full_squad(signup):
    data = signup(email="new@example.com", team_name="New FC", team_country="Brazil")

    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["user"]["email"] == "new@example.com"
    assert data["user"]["is_admin"] is False

    team = data["team"]
    assert team["name"] == "New FC"
    assert team["country"] == "Brazil"
    # Budget is random within the configured range.
    assert settings.TEAM_BUDGET_MIN <= team["budget"] <= settings.TEAM_BUDGET_MAX
    # Team value = 20 players * $1,000,000.
    assert team["value"] == 20 * settings.PLAYER_INITIAL_VALUE

    positions = Counter(p["position"] for p in team["players"])
    assert positions == {"GK": 3, "DEF": 6, "MID": 6, "ATT": 5}


def test_signup_uses_defaults_when_team_details_omitted(signup):
    data = signup(email="defaults@example.com")
    # Default team name is "<local-part>'s Team".
    assert data["team"]["name"] == "defaults's Team"
    assert data["team"]["country"]  # a random country was chosen


def test_signup_rejects_duplicate_email(client, signup):
    signup(email="dupe@example.com")
    resp = client.post(
        "/api/v1/auth/signup",
        json={"email": "dupe@example.com", "password": "password123"},
    )
    assert resp.status_code == 409


def test_signup_validates_input(client):
    # Invalid email + too-short password -> 422 from Pydantic validation.
    resp = client.post(
        "/api/v1/auth/signup", json={"email": "not-an-email", "password": "short"}
    )
    assert resp.status_code == 422


def test_login_returns_token_and_rejects_bad_credentials(client, signup):
    signup(email="login@example.com", password="password123")

    ok = client.post(
        "/api/v1/auth/login",
        data={"username": "login@example.com", "password": "password123"},
    )
    assert ok.status_code == 200
    assert ok.json()["access_token"]

    bad = client.post(
        "/api/v1/auth/login",
        data={"username": "login@example.com", "password": "wrong"},
    )
    assert bad.status_code == 401


def test_me_requires_authentication(client, signup):
    data = signup(email="me@example.com")

    unauth = client.get("/api/v1/auth/me")
    assert unauth.status_code == 401

    authed = client.get("/api/v1/auth/me", headers=auth_header(data["access_token"]))
    assert authed.status_code == 200
    assert authed.json()["email"] == "me@example.com"
