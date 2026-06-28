"""HTTP layer — routers, path operations and dependency wiring.

This package is the only one that knows about HTTP. It translates requests into
service calls and service results into responses. Keeping it thin (no business
logic) is what lets the services be tested without a web server.

* :mod:`app.api.deps`   – reusable dependencies (DB session, current user, admin
                          guard).
* :mod:`app.api.router` – aggregates every route module into one router.
* :mod:`app.api.routes` – one module per resource group.
"""
