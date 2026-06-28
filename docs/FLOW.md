# How it works — request flows

This is a guided tour of what actually happens inside the code on each important
request. Read it top to bottom and you'll understand the whole application. It
assumes you've skimmed [`ARCHITECTURE.md`](ARCHITECTURE.md) for the layer layout.

Every flow follows the same shape:

```
HTTP request
   → route handler (app/api/routes/*.py)       ← validates input with a schema
   → dependency injection (app/api/deps.py)     ← supplies DB session + current user
   → service function (app/services/*.py)       ← the actual business logic
   → models (app/models/*.py)                   ← read/write the database
   → response schema (app/schemas/*.py)         ← shapes the JSON that goes back
```

---

## 0. The generic request lifecycle

Before any specific flow, here's what FastAPI does for **every** request:

1. **Routing** — matches the URL + method to a function in `app/api/routes/`.
2. **Dependencies first** — FastAPI resolves the function's declared
   dependencies *before* calling it:
   - `DbSession` → `get_db()` opens a SQLAlchemy session (closed automatically
     when the response is done).
   - `CurrentUser` → `get_current_user()` validates the JWT and loads the user
     (or returns 401).
   - `AdminUser` → also checks `is_admin` (or returns 403).
3. **Body validation** — the JSON body is parsed into a Pydantic schema. If it
   doesn't fit, FastAPI returns **422** and the handler never runs.
4. **Handler runs** — calls a service, gets back ORM objects.
5. **Response serialization** — the handler's `response_model` converts ORM
   objects to JSON (schemas have `from_attributes=True`).
6. **Errors** — if a service raised an `AppError`, the handler in `main.py`
   turns it into the right status code instead.

---

## 1. Sign-up — `POST /api/v1/auth/signup`

The richest flow: it creates a user, a team, **and** 20 players, then logs the
caller in.

```mermaid
sequenceDiagram
    participant C as Client
    participant R as routes/auth.py
    participant AS as auth_service
    participant TS as team_service
    participant PF as player_factory
    participant DB as Database

    C->>R: POST /auth/signup {email, password, team_name?}
    R->>AS: signup(db, payload)
    AS->>DB: email already taken?
    alt taken
        AS-->>R: raise ConflictError → 409
    else free
        AS->>DB: INSERT user (bcrypt-hashed password)
        AS->>TS: create_team_with_squad(db, owner=user)
        TS->>TS: random budget $2M–$5M
        TS->>DB: INSERT team
        TS->>PF: generate_squad()  (3 GK, 6 DEF, 6 MID, 5 ATT)
        PF-->>TS: 20 GeneratedPlayer data objects
        TS->>DB: INSERT 20 players
        AS->>DB: COMMIT (all-or-nothing)
        R->>R: create_access_token(user.email)
        R-->>C: 201 {access_token, user, team(+squad)}
    end
```

**Step by step (with files):**

1. **`routes/auth.py :: signup`** receives the body already validated into a
   `UserCreate` schema (so email format and password length are guaranteed).
2. It calls **`auth_service.signup(db, payload)`**:
   - Rejects duplicate emails with `ConflictError` (→ 409).
   - Builds a `User`, hashing the password via
     **`core/security.py :: hash_password`** (bcrypt — the plain password is
     never stored).
   - `db.flush()` assigns the new `user.id`.
   - Calls **`team_service.create_team_with_squad`**, which:
     - picks a random budget in `[TEAM_BUDGET_MIN, TEAM_BUDGET_MAX]`,
     - defaults the team name to `"<email-local-part>'s Team"` if none was given,
     - asks **`core/player_factory.py :: generate_squad`** for 20
       `GeneratedPlayer` records in the required position split,
     - turns each into a `Player` row worth `$1,000,000`.
   - **`db.commit()`** — user + team + players are saved in one transaction, so a
     failure leaves *nothing* behind.
3. Back in the route, **`create_access_token`** issues a JWT, and the response is
   assembled as a `SignupResponse` (token + `UserRead` + `TeamRead` including the
   whole squad).

> **Why generate the squad in a service, not the route?** So it can be reused.
> The admin "create user with a team" path calls the exact same
> `create_team_with_squad` function.

---

## 2. Login & authenticated requests

### Login — `POST /api/v1/auth/login`

Uses the OAuth2 *password* form (so Swagger's **Authorize** button works). Send
the email in the `username` field.

1. **`routes/auth.py :: login`** receives `OAuth2PasswordRequestForm`.
2. **`auth_service.authenticate`** looks the user up and calls
   `verify_password`. On failure it raises `AuthenticationError` (→ 401) with the
   *same* message whether the email is unknown or the password is wrong — so
   attackers can't discover which emails exist.
3. On success, a fresh JWT is returned.

### Using the token on a protected request

```mermaid
sequenceDiagram
    participant C as Client
    participant D as deps.get_current_user
    participant SEC as security.decode_access_token
    participant DB as Database
    participant H as route handler

    C->>D: GET /teams/me  (Authorization: Bearer <jwt>)
    D->>SEC: decode_access_token(jwt)
    alt invalid / expired
        SEC-->>D: raises → 401
    else valid
        SEC-->>D: claims {sub: email, is_admin}
        D->>DB: load User by email
        D-->>H: current_user
        H->>H: ...business logic...
        H-->>C: 200 JSON
    end
```

The JWT is **stateless**: it is signed with `JWT_SECRET_KEY`, so the server trusts
its contents (email + `is_admin`) without storing sessions. `is_admin` lives in
the token for cheap role checks, but it's signed, so a user can't flip it to gain
admin rights.

---

## 3. Listing a player on the market — `POST /players/{id}/transfer-list`

1. **`routes/players.py`** loads the player via `player_service.get_player`
   (404 if missing).
2. **`transfer_service.list_player_on_market`**:
   - `ensure_owns_player` → 403 unless the player is on *your* team.
   - 409 if the player already has a listing (`player_id` is unique).
   - inserts a `TransferListing` with your `asking_price`.

Removing a listing (`DELETE …/transfer-list`) is the mirror image: ownership
check, then delete the row.

---

## 4. The transfer — `POST /api/v1/transfers/{listing_id}/buy`

The most important business flow. All five steps happen in **one transaction**.

```mermaid
sequenceDiagram
    participant C as Buyer
    participant R as routes/transfers.py
    participant T as transfer_service.buy_player
    participant DB as Database

    C->>R: POST /transfers/{id}/buy  (Bearer buyer token)
    R->>T: buy_player(db, buyer, listing)
    T->>T: buyer has a team? own player? can afford?
    alt any check fails
        T-->>C: 400 BadRequestError
    else ok
        T->>DB: buyer.budget  -= asking_price
        T->>DB: seller.budget += asking_price
        T->>DB: player.team_id = buyer.team
        T->>DB: player.market_value *= (1 + rand(10%..100%))
        T->>DB: DELETE listing
        T->>DB: COMMIT
        T-->>C: 200 player (new team, higher value)
    end
```

**The rules, enforced in `transfer_service.buy_player`:**

1. **Guards** (all → 400 `BadRequestError`):
   - the buyer must have a team,
   - you cannot buy a player already on your team,
   - your `budget` must be ≥ the asking price.
2. **Money moves:** buyer's budget decreases, seller's increases, by exactly the
   asking price.
3. **Ownership moves:** `player.team_id` becomes the buyer's team id.
4. **Value grows:** `increase_value_on_transfer` multiplies the market value by
   `1 + p/100` where `p` is uniformly random in `[10, 100]`. This is a **pure
   function**, unit-tested at its boundaries in
   `tests/unit/test_transfer_service.py`.
5. **Listing removed:** the player is no longer for sale.

Because everything is followed by a single `db.commit()`, a failure at any point
rolls the whole thing back — budgets and ownership can never end up inconsistent.

---

## 5. Browsing & filtering the market — `GET /api/v1/transfers`

`transfer_service.get_market` builds one SQL query that joins
`TransferListing → Player → Team`, then conditionally adds `WHERE` clauses for
whichever filters were supplied:

| Query param | Matches |
|---|---|
| `country` | the player's country (case-insensitive substring) |
| `team_name` | the selling team's name |
| `player_name` | first name, last name, **or** full name |
| `min_value` / `max_value` | bounds on the asking price |

All filters are optional and combine with `AND`. The response (`TransferListingRead`)
includes the player **and** who is selling (`team_name`, `team_country`), surfaced
via convenience properties on the `TransferListing` model so the client doesn't
have to walk relationships itself.

---

## 6. Admin actions — `…/admin/*`

Every admin route declares the `AdminUser` dependency, so the role check happens
*before* the handler runs — a non-admin token is rejected with **403** centrally.

Admins bypass the ownership rules that constrain managers:

- **Users:** list / create (optionally with an auto-team) / read / update
  (email, password, `is_admin`) / delete (cascades to team + players).
- **Teams:** create an empty team for a user / edit any field incl. **budget** /
  delete.
- **Players:** create on any team / edit **any** field incl. **market value,
  age, position, owning team** / delete / put on the market.

`admin_service.update_player` shows a neat trick: it applies a partial update by
iterating `payload.model_dump(exclude_unset=True)` — only fields the admin
actually sent are changed.

---

## 7. Where the spec rules live (quick index)

| Rule | Code |
|---|---|
| 3 GK / 6 DEF / 6 MID / 5 ATT, 20 total | `core/config.py :: squad_composition`, `player_factory.generate_squad` |
| Player starts at $1,000,000 | `config.PLAYER_INITIAL_VALUE` → `player_factory.generate_player` |
| Team budget $2M–$5M | `team_service.random_budget` |
| Age 18–40 | `config.PLAYER_AGE_*` → `player_factory.generate_player` |
| Team value = Σ player values | `models/team.py :: Team.value` |
| Owner edits name/country only | `schemas/*OwnerUpdate` (omit other fields) |
| Asking price set when listing | `transfer_service.list_player_on_market` |
| Budgets update on transfer | `transfer_service.buy_player` |
| +10%…+100% value on transfer | `transfer_service.increase_value_on_transfer` |
| One team per user | `teams.owner_id UNIQUE` (`models/team.py`) |
| Admin can change any value | `admin_service.update_player/_team` |

You now have the full mental model — pick any endpoint in `/docs` and you should
be able to predict exactly which service function it calls and what it does.
