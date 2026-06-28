"""Service layer — all business logic lives here.

A *service* is a collection of plain functions that take a SQLAlchemy
``Session`` plus already-validated input and carry out one unit of work (sign a
user up, transfer a player, ...). They:

* own database reads/writes and transaction boundaries (``commit``),
* enforce the rules of the game (budget checks, ownership, value increases),
* raise domain errors from :mod:`app.core.exceptions` on failure.

Route handlers (``app.api``) stay thin: validate input via schemas, call a
service, return the result. This separation is what makes the logic easy to
unit-test in isolation.

Modules:

* :mod:`app.services.auth_service`     – sign-up & login.
* :mod:`app.services.team_service`     – team creation (with squad) & editing.
* :mod:`app.services.player_service`   – owner-side player edits.
* :mod:`app.services.transfer_service` – the transfer market.
* :mod:`app.services.admin_service`    – administrator CRUD across all entities.
"""
