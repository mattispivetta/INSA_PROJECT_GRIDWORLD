import pytest

from gridworld.s4.invincibility import Invincibility


def test_effect_counts_phases_and_stops_at_zero():
    """Supplied example."""
    effect = Invincibility()
    assert effect.remaining == 0
    effect.activate(5)
    assert effect.remaining == 5
    for remaining in [4, 3, 2, 1, 0, 0]:
        effect.tick()
        assert effect.remaining == remaining


def test_effect_starts_at_zero_and_tick_stays_at_zero():
    effect = Invincibility()
    assert effect.remaining == 0
    effect.tick()
    assert effect.remaining == 0


def test_default_activation_lasts_five_phases():
    effect = Invincibility()
    effect.activate()
    assert effect.remaining == 5


def test_activation_replaces_the_duration_instead_of_adding():
    effect = Invincibility()
    effect.activate(5)
    effect.tick()
    effect.tick()
    effect.activate(5)                  # a second star resets to five, not 3 + 5
    assert effect.remaining == 5
    effect.activate(2)
    assert effect.remaining == 2


def test_zero_duration_is_allowed():
    effect = Invincibility()
    effect.activate(3)
    effect.activate(0)
    assert effect.remaining == 0


@pytest.mark.parametrize("turns", [-1, -5])
def test_negative_duration_is_refused_without_change(turns):
    effect = Invincibility()
    effect.activate(3)
    with pytest.raises(ValueError):
        effect.activate(turns)
    assert effect.remaining == 3


def test_effects_are_independent():
    first, second = Invincibility(), Invincibility()
    first.activate(5)
    first.tick()
    assert first.remaining == 4
    assert second.remaining == 0
