"""Application configuration.

All tunable values live here in a single, typed :class:`Settings` object. Values
are read (in order of precedence) from:

1. real environment variables, then
2. a local ``.env`` file (see ``.env.example``), then
3. the defaults defined on the class below.

Everything else in the codebase imports the singleton :data:`settings` rather
than reading ``os.environ`` directly, so there is exactly one source of truth.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed application settings.

    Pydantic validates and coerces every field (e.g. a string ``"60"`` coming
    from the environment becomes the integer ``60``). If a value cannot be
    coerced the app fails fast at start-up instead of misbehaving later.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",  # ignore unrelated env vars instead of crashing
    )

    # -- General -----------------------------------------------------------
    PROJECT_NAME: str = "Fantasy Soccer Manager API"
    API_V1_PREFIX: str = "/api/v1"

    # -- Database ----------------------------------------------------------
    # Default is a local SQLite file so the project runs with zero setup.
    DATABASE_URL: str = "sqlite:///./soccer_manager.db"

    # -- Authentication (JWT) ---------------------------------------------
    # NOTE: override JWT_SECRET_KEY in production via the environment.
    JWT_SECRET_KEY: str = "dev-secret-change-me-please-0123456789abcdef"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # -- Game rules: money -------------------------------------------------
    # Every generated player starts at this market value.
    PLAYER_INITIAL_VALUE: float = 1_000_000
    # A new team gets a random cash budget in this (inclusive) range.
    TEAM_BUDGET_MIN: float = 2_000_000
    TEAM_BUDGET_MAX: float = 5_000_000

    # -- Game rules: players ----------------------------------------------
    PLAYER_AGE_MIN: int = 18
    PLAYER_AGE_MAX: int = 40

    # When a player is transferred their value grows by a random percentage
    # somewhere in this (inclusive) range.
    TRANSFER_INCREASE_MIN_PERCENT: int = 10
    TRANSFER_INCREASE_MAX_PERCENT: int = 100

    # -- Game rules: squad composition ------------------------------------
    # How many of each position a brand-new team is generated with.
    # The keys must match app.models.player.Position values.
    SQUAD_GOALKEEPERS: int = 3
    SQUAD_DEFENDERS: int = 6
    SQUAD_MIDFIELDERS: int = 6
    SQUAD_ATTACKERS: int = 5

    @property
    def squad_composition(self) -> dict[str, int]:
        """Return the squad blueprint as ``{position_code: count}``.

        Used by the player factory to know how many players of each position to
        create for a new team. The total here is 3 + 6 + 6 + 5 = 20 players.
        """
        return {
            "GK": self.SQUAD_GOALKEEPERS,
            "DEF": self.SQUAD_DEFENDERS,
            "MID": self.SQUAD_MIDFIELDERS,
            "ATT": self.SQUAD_ATTACKERS,
        }


@lru_cache
def get_settings() -> Settings:
    """Return the singleton :class:`Settings` instance.

    ``lru_cache`` guarantees the ``.env`` file and environment are parsed only
    once per process. Tests can override configuration by clearing this cache or
    by monkeypatching the returned object.
    """
    return Settings()


# Convenient module-level singleton for the common case.
settings = get_settings()
