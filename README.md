# ⚽ Fantasy Soccer Manager API

A REST API where football fans create a fantasy team, manage their squad, and
buy/sell players on an open transfer market. Built with **FastAPI**, **SQLAlchemy
2.0** and **JWT** authentication.

> **New here? Read the docs in this order**
> 1. This README — setup, run, and a map of the project.
> 2. [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — how the code is organised and *why*.
> 3. [`docs/FLOW.md`](docs/FLOW.md) — a line-by-line walkthrough of what happens
>    on every important request (sign-up, login, transfer …).
>
> Every source file also starts with a docstring explaining its job.

---

## 1. What it does (feature checklist)

| Requirement | Where it lives |
|---|---|
| Create an account & log in (JWT) | [`routes/auth.py`](app/api/routes/auth.py), [`services/auth_service.py`](app/services/auth_service.py) |
| One team per user (identified by email) | `unique` constraints in [`models/`](app/models) |
| Auto-generate a 20-player squad (3 GK, 6 DEF, 6 MID, 5 ATT) | [`core/player_factory.py`](app/core/player_factory.py), [`services/team_service.py`](app/services/team_service.py) |
| Each player starts at $1,000,000 | [`core/config.py`](app/core/config.py) |
| Team gets a random $2M–$5M budget | [`services/team_service.py`](app/services/team_service.py) |
| View team & players; team value = Σ player values | [`routes/teams.py`](app/api/routes/teams.py), `Team.value` in [`models/team.py`](app/models/team.py) |
| Edit team (name, country) and players (name, country) | owner-update schemas in [`schemas/`](app/schemas) |
| Player fields: name, country, age (18–40), value, optional career goals | [`models/player.py`](app/models/player.py) |
| Put a player on a transfer list with an asking price | [`routes/players.py`](app/api/routes/players.py), [`services/transfer_service.py`](app/services/transfer_service.py) |
| Browse market; filter by country, team, player name, value | [`routes/transfers.py`](app/api/routes/transfers.py) |
| Buy a player → budgets update, value grows a random **10–100%** | [`services/transfer_service.py`](app/services/transfer_service.py) |
| Administrator role: CRUD users/teams/players, change any value | [`routes/admin.py`](app/api/routes/admin.py), [`services/admin_service.py`](app/services/admin_service.py) |
| Full API for every user & admin action incl. auth | the whole `app/api` package |
| Unit & e2e tests | [`tests/`](tests) |

## 2. Tech stack

- **FastAPI** — web framework + automatic OpenAPI/Swagger docs.
- **SQLAlchemy 2.0** — ORM. **SQLite** by default (zero setup); swap to Postgres
  by changing one env var.
- **Pydantic v2** — request/response validation and settings.
- **PyJWT** + **bcrypt** — stateless auth and password hashing.
- **pytest** + **httpx** — testing.

## 3. Quick start

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. (optional) create your own config
cp .env.example .env                # then edit JWT_SECRET_KEY etc.

# 4. Run the API
uvicorn app.main:app --reload
```

Now open **http://127.0.0.1:8000/docs** — interactive Swagger UI for every
endpoint. The database file (`soccer_manager.db`) is created automatically on
first run.

### Try it in 30 seconds (Swagger UI)

1. `POST /api/v1/auth/signup` with an email + password. The response contains an
   `access_token` **and** your freshly generated 20-player squad.
2. Click the green **Authorize** button (top-right), paste the token → you are
   logged in for every protected endpoint.
3. Explore: `GET /api/v1/teams/me`, list a player for sale, browse the market…

A complete two-manager transfer story is in [`docs/FLOW.md`](docs/FLOW.md).

## 4. Project structure

```
app/
├── main.py                 # builds the FastAPI app (entry point)
├── core/                   # infrastructure with no app-specific deps
│   ├── config.py           #   typed settings (.env)
│   ├── database.py         #   engine, Session, Base
│   ├── security.py         #   password hashing + JWT
│   ├── player_factory.py   #   random squad generation
│   └── exceptions.py       #   domain errors (mapped to HTTP codes)
├── models/                 # SQLAlchemy tables: User, Team, Player, TransferListing
├── schemas/                # Pydantic request/response shapes
├── services/               # ALL business logic (one module per domain)
└── api/
    ├── deps.py             # get_db, get_current_user, get_current_admin
    ├── router.py           # combines all route modules
    └── routes/             # thin HTTP handlers: auth, teams, players, transfers, admin
scripts/create_admin.py     # bootstrap an administrator
tests/{unit,e2e}/           # unit + end-to-end tests
docs/                       # ARCHITECTURE.md, FLOW.md
```

The dependency direction is strictly one-way — see
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md):

```
api  ──▶  services  ──▶  models
  └───────────┴────────▶  core (config, db, security, exceptions)
```

## 5. API reference (summary)

All endpoints are prefixed with **`/api/v1`**. 🔒 = requires a bearer token,
👑 = requires an admin token.

### Authentication
| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/signup` | Register; returns token + team + squad |
| POST | `/auth/login` | Exchange email/password (form) for a token |
| GET  | `/auth/me` 🔒 | Current account info |

### My team
| Method | Path | Purpose |
|---|---|---|
| GET   | `/teams/me` 🔒 | Your team incl. squad and value |
| PATCH | `/teams/me` 🔒 | Edit team name / country |
| GET   | `/teams/me/players` 🔒 | Just your squad |

### Players & market
| Method | Path | Purpose |
|---|---|---|
| GET    | `/players/{id}` 🔒 | View a player |
| PATCH  | `/players/{id}` 🔒 | Edit a player you own (name, country) |
| POST   | `/players/{id}/transfer-list` 🔒 | List your player for sale |
| DELETE | `/players/{id}/transfer-list` 🔒 | Remove from market |
| GET    | `/transfers` 🔒 | Browse market (`country`, `team_name`, `player_name`, `min_value`, `max_value`) |
| POST   | `/transfers/{listing_id}/buy` 🔒 | Buy a listed player |

### Admin 👑
| Method | Path | Purpose |
|---|---|---|
| GET/POST | `/admin/users`, `/admin/teams`, `/admin/players` | List / create |
| GET/PATCH/DELETE | `/admin/{users,teams,players}/{id}` | Read / update / delete |
| POST | `/admin/players/{id}/transfer-list` | Put any player on the market |

## 6. Authentication, in one paragraph

Sign-up and login both return a signed **JWT**. Send it on every protected
request as the header `Authorization: Bearer <token>`. The token encodes the
user's email (`sub`) and an `is_admin` flag, so the server authorises requests
without a session store. Passwords are never stored — only a bcrypt hash. Details
and the exact request lifecycle are in [`docs/FLOW.md`](docs/FLOW.md#authentication).

## 7. Becoming an admin

There is no public "sign up as admin" route (that would be a security hole).
Bootstrap one with the helper script:

```bash
python -m scripts.create_admin --email admin@example.com --password yourpassword
```

It creates the admin (or promotes an existing user). Then log in normally to get
an admin token.

## 8. Running the tests

```bash
python -m pytest            # all 44 tests
python -m pytest tests/unit # just the fast unit tests
python -m pytest -v         # verbose
```

- **`tests/unit`** — pure functions (password hashing, JWT, squad generation,
  the value-increase rule). No database, milliseconds to run.
- **`tests/e2e`** — every endpoint exercised through `TestClient` against a fresh
  in-memory database per test.

## 9. Configuration

Everything is configured through environment variables (or a `.env` file); see
[`.env.example`](.env.example) for the full list and
[`app/core/config.py`](app/core/config.py) for defaults. The most important:

| Variable | Default | Notes |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./soccer_manager.db` | Any SQLAlchemy URL (e.g. Postgres) |
| `JWT_SECRET_KEY` | dev placeholder | **Set a long random value in production** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime |
| `TEAM_BUDGET_MIN` / `MAX` | `2_000_000` / `5_000_000` | Starting budget range |
| `TRANSFER_INCREASE_MIN_PERCENT` / `MAX` | `10` / `100` | Value growth on transfer |

## 10. Design notes

- **Money is stored as floats rounded to cents.** Fine for this domain; a
  real-money system would use integers/`Decimal`.
- **Tables are auto-created at start-up** instead of using migrations, to keep
  setup to zero commands. A production system would add Alembic.
- **Services raise domain errors, not HTTP errors.** One handler in `main.py`
  maps them to status codes, which keeps the business logic framework-agnostic
  and unit-testable.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full rationale.
