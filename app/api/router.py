"""Aggregate API router.

Collects every individual route module into a single ``api_router`` that
:mod:`app.main` mounts under the configured version prefix (``/api/v1``). Adding a
new resource group is a one-line ``include_router`` here.
"""

from fastapi import APIRouter

from app.api.routes import admin, auth, players, teams, transfers

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(teams.router)
api_router.include_router(players.router)
api_router.include_router(transfers.router)
api_router.include_router(admin.router)
