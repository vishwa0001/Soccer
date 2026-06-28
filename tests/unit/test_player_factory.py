"""Unit tests for app.core.player_factory (random squad generation)."""

import random
from collections import Counter

from app.core.config import settings
from app.core.player_factory import (
    COUNTRIES,
    generate_player,
    generate_squad,
)


def test_squad_has_exactly_twenty_players_in_the_required_split():
    squad = generate_squad()
    assert len(squad) == 20

    counts = Counter(p.position for p in squad)
    assert counts == {"GK": 3, "DEF": 6, "MID": 6, "ATT": 5}


def test_generated_players_have_valid_attributes():
    for player in generate_squad():
        assert settings.PLAYER_AGE_MIN <= player.age <= settings.PLAYER_AGE_MAX
        assert player.market_value == settings.PLAYER_INITIAL_VALUE
        assert player.country in COUNTRIES
        assert player.position in {"GK", "DEF", "MID", "ATT"}
        assert player.goals is None or player.goals >= 0
        assert player.first_name and player.last_name


def test_generation_is_deterministic_with_a_seeded_rng():
    squad_a = generate_squad(rng=random.Random(42))
    squad_b = generate_squad(rng=random.Random(42))
    assert squad_a == squad_b  # frozen dataclasses compare by value


def test_custom_composition_is_respected():
    squad = generate_squad(composition={"GK": 1, "ATT": 2})
    assert len(squad) == 3
    assert Counter(p.position for p in squad) == {"GK": 1, "ATT": 2}


def test_single_player_uses_initial_value():
    player = generate_player("ATT", rng=random.Random(1))
    assert player.position == "ATT"
    assert player.market_value == settings.PLAYER_INITIAL_VALUE
