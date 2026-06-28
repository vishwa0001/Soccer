"""Test suite for the Fantasy Soccer Manager API.

* ``tests/unit`` – fast, isolated tests of pure functions (security, the player
  factory, the value-increase rule). No database, no HTTP.
* ``tests/e2e``  – full request/response tests driven through FastAPI's
  ``TestClient`` against an in-memory SQLite database.

Shared fixtures live in :mod:`tests.conftest`.
"""
