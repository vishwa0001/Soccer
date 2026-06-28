"""Cross-cutting infrastructure for the application.

This package intentionally has **no dependency on the rest of the app** (it does
not import models, services or routes). That keeps it reusable and makes the
dependency graph easy to reason about:

* :mod:`app.core.config`         – typed settings loaded from environment/.env.
* :mod:`app.core.database`       – SQLAlchemy engine, session factory and Base.
* :mod:`app.core.security`       – password hashing + JWT creation/validation.
* :mod:`app.core.player_factory` – generates the random squad given to a new
                                   team on sign-up.
"""
