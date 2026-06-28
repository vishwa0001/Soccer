"""Fantasy Soccer Manager API.

Top-level application package. The sub-packages are organised in layers so the
flow of a request is always one-directional (see docs/FLOW.md):

    api  ->  services  ->  models / core

* ``app.core``     – cross-cutting infrastructure: configuration, database
                     engine/session, security (JWT + password hashing) and the
                     random player factory.
* ``app.models``   – SQLAlchemy ORM models (the database tables).
* ``app.schemas``  – Pydantic models that define the JSON shape of every
                     request and response.
* ``app.services`` – business logic. Everything that "does something" (sign a
                     user up, transfer a player, ...) lives here.
* ``app.api``      – thin HTTP layer: routers, path operations and the
                     dependency-injection helpers that wire requests to
                     services.
* ``app.main``     – builds and configures the FastAPI application.
"""

__version__ = "1.0.0"
