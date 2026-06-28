# Architecture

This document explains **how the project is organised and why**. For a runtime
walkthrough of individual requests, see [`FLOW.md`](FLOW.md).

---

## 1. The big picture: layered architecture

The code is split into layers, and dependencies only ever point **downward**.
A higher layer may call the layer below it, never the other way around. This is
the single most important idea in the codebase — it is what keeps each piece
small, replaceable and testable.

```mermaid
flowchart TD
    Client([HTTP client / Swagger UI])
    subgraph API["app.api  (HTTP layer)"]
        routes["routes/*.py — path operations"]
        deps["deps.py — get_db, current_user, admin"]
    end
    subgraph SVC["app.services  (business logic)"]
        services["auth / team / player / transfer / admin"]
    end
    subgraph DATA["data + infrastructure"]
        models["app.models — ORM tables"]
        schemas["app.schemas — Pydantic I/O"]
        core["app.core — config, db, security, factory, exceptions"]
    end

    Client -->|JSON over HTTP| routes
    routes --> deps
    routes --> services
    routes --> schemas
    services --> models
    services --> core
    models --> core
    schemas --> models
```

**Why this matters**

- **Routes are thin.** A handler validates input (via a schema), calls one
  service function, and returns the result. No business rules live in the HTTP
  layer, so the rules can be tested without a web server.
- **Services own the rules and the database.** "Can this user afford the player?",
  "increase the value by 10–100%", "one team per user" — all here.
- **`core` knows nothing about the app.** Config, the DB engine, JWT/password
  helpers and the player factory have no imports from `models`/`services`/`api`,
  so they are trivially reusable and unit-testable.

### Why separate models *and* schemas?

They answer different questions:

| | `app.models` (SQLAlchemy) | `app.schemas` (Pydantic) |
|---|---|---|
| Question | How is data **stored**? | How is data **exchanged** over HTTP? |
| Example | `Player.market_value` is a column | `PlayerOwnerUpdate` *omits* `market_value` so owners can't change it |

The rule "a team owner may rename a player but not change its value" is expressed
simply by which fields each schema contains. Three write-schemas exist for a
player — owner-update, admin-create, admin-update — precisely because the allowed
fields differ by who is asking.

---

## 2. Folder-by-folder

```
app/
├── main.py            Builds the FastAPI app: lifespan (create tables),
│                      the domain-error handler, and mounts the router.
│
├── core/              Infrastructure. No dependency on the rest of the app.
│   ├── config.py        Typed Settings from env/.env (one source of truth).
│   ├── database.py      Engine, SessionLocal factory, declarative Base.
│   ├── security.py      hash/verify password, create/decode JWT.
│   ├── player_factory.py Random GeneratedPlayer / squad data objects.
│   └── exceptions.py    AppError hierarchy (NotFound, Conflict, …).
│
├── models/            The database. One file per table.
│   ├── user.py          User (email, hashed_password, is_admin).
│   ├── team.py          Team (name, country, budget; .value property).
│   ├── player.py        Player + Position enum.
│   └── transfer.py      TransferListing (a player for sale).
│
├── schemas/           The JSON contract. One file per resource.
│   ├── user.py, team.py, player.py, transfer.py
│   ├── token.py         Token + decoded TokenPayload.
│   └── auth.py          SignupResponse (token + user + team bundle).
│
├── services/          Business logic. One module per domain.
│   ├── auth_service.py     signup(), authenticate(), get_user_by_email().
│   ├── team_service.py     create_team_with_squad(), update_team().
│   ├── player_service.py   get_player(), ownership checks, owner edits.
│   ├── transfer_service.py list/unlist, get_market(filters), buy_player().
│   └── admin_service.py    CRUD across users/teams/players.
│
└── api/               HTTP layer.
    ├── deps.py          Reusable dependencies (DB session, auth guards).
    ├── router.py        Aggregates every route module.
    └── routes/          auth, teams, players, transfers, admin.
```

---

## 3. Data model

```mermaid
erDiagram
    USER ||--|| TEAM : "owns (1:1)"
    TEAM ||--o{ PLAYER : "has squad (1:N)"
    PLAYER ||--o| TRANSFER_LISTING : "may be listed (1:0..1)"

    USER {
        int id PK
        string email UK
        string hashed_password
        bool is_admin
        datetime created_at
    }
    TEAM {
        int id PK
        string name
        string country
        float budget
        int owner_id FK "UNIQUE → one team per user"
    }
    PLAYER {
        int id PK
        string first_name
        string last_name
        string country
        int age
        enum position "GK|DEF|MID|ATT"
        float market_value
        int goals "nullable"
        int team_id FK
    }
    TRANSFER_LISTING {
        int id PK
        int player_id FK "UNIQUE → one listing per player"
        float asking_price
        datetime listed_at
    }
```

Key rules enforced at the **database level** (not just in code):

- `users.email` is unique → no duplicate accounts.
- `teams.owner_id` is unique → **one team per user**.
- `transfer_listings.player_id` is unique → a player is listed at most once.
- `ON DELETE CASCADE` + ORM cascades → deleting a user removes their team, its
  players, and any listings, in one go (used by the admin "delete user" action).

**Derived, never stored:** a team's *value* is a Python property that sums its
players' market values (`Team.value`). Because it is computed on read, it can
never drift out of sync with the squad.

---

## 4. Error handling strategy

Services never import FastAPI. Instead they raise semantic errors from
`core/exceptions.py`:

```python
# in a service
if buyer_team.budget < price:
    raise BadRequestError("Insufficient budget …")
```

A single handler in `main.py` turns any `AppError` into a clean JSON response:

```python
@app.exception_handler(AppError)
async def handle_app_error(request, exc):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
```

| Exception | HTTP status |
|---|---|
| `BadRequestError` | 400 |
| `AuthenticationError` | 401 |
| `PermissionDeniedError` | 403 |
| `NotFoundError` | 404 |
| `ConflictError` | 409 |

Pure validation problems (e.g. a malformed email) are caught by Pydantic and
returned as **422** automatically by FastAPI. The two auth *dependencies* raise
FastAPI's `HTTPException(401/403)` directly, because they are inherently part of
the HTTP layer.

---

## 5. Authentication & authorisation

- **Authentication** (who are you?) — `get_current_user` in `deps.py` reads the
  `Authorization: Bearer <jwt>` header, validates the signature/expiry, and loads
  the `User`.
- **Authorisation** (are you allowed?) — two flavours:
  - *Role*: `get_current_admin` rejects non-admins with 403. Every `/admin`
    route depends on it.
  - *Ownership*: `player_service.ensure_owns_player` rejects edits/listings of
    players you don't own with 403.

The JWT carries an `is_admin` claim so role checks need no extra DB read, while
ownership checks always consult the database (the source of truth).

---

## 6. Testing strategy

| Layer | Test type | How |
|---|---|---|
| `core`, pure rules | **unit** | Call the function directly; inject a seeded RNG for determinism. |
| Endpoints + wiring | **e2e** | `TestClient` → in-memory SQLite, one fresh DB per test (see `tests/conftest.py`). |

Because business logic lives in services and pure helpers, the most important
rules (value increase, squad composition, password/JWT) are covered by fast unit
tests, while the e2e tests prove the whole stack — routing, auth, serialization,
persistence — works together.

---

## 7. Deliberate simplifications

These keep the project approachable; each has a clear production upgrade path.

| Simplification | Production approach |
|---|---|
| Tables auto-created at startup | Alembic migrations |
| SQLite file | PostgreSQL (`DATABASE_URL`) |
| Money as rounded floats | Integer cents or `Decimal` |
| Synchronous SQLAlchemy | Async engine + `async def` routes |
| Default dev `JWT_SECRET_KEY` | Secret from a vault/env, rotated |
