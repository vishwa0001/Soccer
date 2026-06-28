"""Application factory — builds and configures the FastAPI app.

Run it with::

    uvicorn app.main:app --reload

What this module wires together:

1. **Database tables** are created on start-up (a lightweight stand-in for
   migrations) via a lifespan handler.
2. **Domain errors** raised by services are converted to clean JSON responses by
   a single exception handler.
3. **Routes** are mounted under the version prefix (``/api/v1``).
4. **Docs** are served at ``/docs`` (Swagger UI) and ``/redoc``.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

# Importing the models package registers every table on Base.metadata, which
# create_all_tables() then needs in order to create them.
import app.models  # noqa: F401
from app.api.router import api_router
from app.core.config import settings
from app.core.database import create_all_tables
from app.core.exceptions import AppError

DESCRIPTION = """
A **fantasy soccer manager** API. Create an account, get a randomly generated
20-player squad, manage your team and trade players on an open transfer market.

### How to use these docs
1. `POST /api/v1/auth/signup` to create an account — the response includes an
   access token *and* your new squad.
2. Click **Authorize** (top right), paste the token, and you can call every
   protected endpoint.
3. List a player for sale, then log in as another manager to buy them.

See `docs/FLOW.md` in the repository for an end-to-end walkthrough.
"""

# Human-friendly descriptions for the tag groups shown in the docs sidebar.
OPENAPI_TAGS = [
    {"name": "Authentication", "description": "Sign up, log in, inspect your account."},
    {"name": "My Team", "description": "View and edit your own team."},
    {"name": "Players", "description": "View players and list them on the market."},
    {"name": "Transfer Market", "description": "Browse listings and buy players."},
    {"name": "Admin", "description": "Administrator-only CRUD across all entities."},
    {"name": "Health", "description": "Service liveness check."},
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start-up / shut-down hook.

    On start-up we ensure all tables exist. (Nothing to clean up on shutdown.)
    """
    create_all_tables()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description=DESCRIPTION,
    version="1.0.0",
    openapi_tags=OPENAPI_TAGS,
    lifespan=lifespan,
)


@app.exception_handler(AppError)
async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
    """Translate any domain error into ``{"detail": ...}`` with its status code.

    This is why services can raise semantic errors (e.g. ``NotFoundError``)
    without importing anything from FastAPI.
    """
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.get("/", tags=["Health"])
def health_check() -> dict:
    """Liveness probe — confirms the service is up and points at the docs."""
    return {
        "status": "ok",
        "service": settings.PROJECT_NAME,
        "version": app.version,
        "docs": "/docs",
    }


# Mount every versioned route under /api/v1.
app.include_router(api_router, prefix=settings.API_V1_PREFIX)
