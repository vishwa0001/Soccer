"""Unit tests for the pure value-increase rule in transfer_service.

These verify the "+10% to +100% on transfer" requirement without any database.
"""

import random

from app.core.config import settings
from app.services.transfer_service import increase_value_on_transfer


class _FixedRng:
    """A stand-in RNG whose ``uniform`` always returns a preset value.

    Lets us pin the random percentage to its boundaries and assert the exact
    resulting value.
    """

    def __init__(self, value: float) -> None:
        self._value = value

    def uniform(self, _low: float, _high: float) -> float:
        return self._value


def test_minimum_increase_is_ten_percent():
    rng = _FixedRng(settings.TRANSFER_INCREASE_MIN_PERCENT)  # 10
    assert increase_value_on_transfer(1_000_000, rng=rng) == 1_100_000.00


def test_maximum_increase_is_one_hundred_percent():
    rng = _FixedRng(settings.TRANSFER_INCREASE_MAX_PERCENT)  # 100
    assert increase_value_on_transfer(1_000_000, rng=rng) == 2_000_000.00


def test_random_increase_always_stays_within_bounds():
    rng = random.Random(123)
    base = 1_000_000
    low = base * (1 + settings.TRANSFER_INCREASE_MIN_PERCENT / 100)
    high = base * (1 + settings.TRANSFER_INCREASE_MAX_PERCENT / 100)
    for _ in range(1000):
        new_value = increase_value_on_transfer(base, rng=rng)
        assert low <= new_value <= high


def test_value_strictly_increases():
    rng = random.Random(7)
    assert increase_value_on_transfer(500_000, rng=rng) > 500_000
