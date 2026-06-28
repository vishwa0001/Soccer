"""Random player (and squad) generation.

When a user signs up the system must invent a 20-player squad for them. This
module does exactly that and nothing else: it returns plain
:class:`GeneratedPlayer` data objects, leaving the service layer to turn them
into database rows. Keeping it free of any DB/ORM code makes it trivial to unit
test (see ``tests/unit/test_player_factory.py``).

Determinism for tests
---------------------
Every public function accepts an optional ``rng`` (a :class:`random.Random`).
Passing a seeded instance makes generation reproducible:

    >>> import random
    >>> squad = generate_squad(rng=random.Random(42))
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Optional

from app.core.config import settings

# ---------------------------------------------------------------------------
# Name / country pools used to make generated players look believable.
# These are deliberately just data — extend them freely.
# ---------------------------------------------------------------------------
FIRST_NAMES: list[str] = [
    "Liam", "Noah", "Lucas", "Mateo", "Diego", "Hugo", "Leon", "Marco",
    "Kai", "Ali", "Omar", "Yusuf", "Andre", "Pedro", "Sergio", "Ivan",
    "Tom", "Max", "Felix", "Bruno", "Carlos", "Sami", "Nico", "Erik",
    "Jude", "Phil", "Kylian", "Vini", "Rafael", "Joao",
]

LAST_NAMES: list[str] = [
    "Silva", "Santos", "Garcia", "Muller", "Rossi", "Kova", "Hassan",
    "Diallo", "Nakamura", "Andersson", "Novak", "Bauer", "Costa", "Mendez",
    "Ferrari", "Bianchi", "Schmidt", "Dubois", "Fernandes", "Lopez",
    "Khan", "Petrov", "Olsen", "Walsh", "Bellingham", "Foden", "Mbappe",
    "Vinicius", "Leao", "Haaland",
]

COUNTRIES: list[str] = [
    "England", "Spain", "Brazil", "Germany", "France", "Italy", "Portugal",
    "Argentina", "Netherlands", "Croatia", "Japan", "Senegal", "Morocco",
    "Belgium", "Uruguay", "Mexico", "USA", "Nigeria", "Sweden", "Norway",
]

# Rough career-goal ceilings per position, so generated numbers look plausible
# (a striker tends to have scored more than a keeper). Goals are an optional
# field, but generated players always get a number.
_GOAL_CEILING_BY_POSITION: dict[str, int] = {
    "GK": 3,
    "DEF": 30,
    "MID": 90,
    "ATT": 180,
}


@dataclass(frozen=True)
class GeneratedPlayer:
    """A plain, database-agnostic description of a freshly generated player.

    The service layer copies these fields onto a real
    :class:`app.models.player.Player` ORM object.
    """

    first_name: str
    last_name: str
    country: str
    age: int
    position: str  # one of "GK", "DEF", "MID", "ATT"
    market_value: float
    goals: Optional[int]


def random_country(rng: Optional[random.Random] = None) -> str:
    """Return a random country name from :data:`COUNTRIES`."""
    rng = rng or random
    return rng.choice(COUNTRIES)


def generate_player(position: str, rng: Optional[random.Random] = None) -> GeneratedPlayer:
    """Generate a single player for the given ``position`` code (e.g. ``"GK"``).

    Name, country, age and career goals are randomised; the market value is the
    fixed starting value from settings (``$1,000,000`` by default).
    """
    rng = rng or random
    goal_ceiling = _GOAL_CEILING_BY_POSITION.get(position, 50)
    return GeneratedPlayer(
        first_name=rng.choice(FIRST_NAMES),
        last_name=rng.choice(LAST_NAMES),
        country=rng.choice(COUNTRIES),
        age=rng.randint(settings.PLAYER_AGE_MIN, settings.PLAYER_AGE_MAX),
        position=position,
        market_value=float(settings.PLAYER_INITIAL_VALUE),
        goals=rng.randint(0, goal_ceiling),
    )


def generate_squad(
    composition: Optional[dict[str, int]] = None,
    rng: Optional[random.Random] = None,
) -> list[GeneratedPlayer]:
    """Generate a full squad.

    Parameters
    ----------
    composition:
        ``{position_code: count}``. Defaults to ``settings.squad_composition``
        (3 GK, 6 DEF, 6 MID, 5 ATT = 20 players).
    rng:
        Optional seeded RNG for deterministic output in tests.

    Returns
    -------
    list[GeneratedPlayer]
        Players grouped by position, in the order GK → DEF → MID → ATT.
    """
    rng = rng or random
    composition = composition or settings.squad_composition

    squad: list[GeneratedPlayer] = []
    for position, count in composition.items():
        for _ in range(count):
            squad.append(generate_player(position, rng=rng))
    return squad
