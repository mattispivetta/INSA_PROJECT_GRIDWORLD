from gridworld.s4.enemies import BaseEnemy
from gridworld.s4.star import Star
from testing.s4_fakes import FakeWorld, FixedRandom

HIDE = FixedRandom(0.25)    # random() < 0.5: the star toggles
KEEP = FixedRandom(0.75)    # random() >= 0.5: nothing changes


def test_hidden_star_returns_but_collected_star_does_not():
    """Supplied example."""
    star = Star("star-1", 2, 2)
    world, rng = FakeWorld(), FixedRandom(0.25)
    star.update(world, rng)
    assert star.to_state() is None
    assert star.collect() is False
    star.update(world, rng)
    assert star.to_state()["appearance"] == "star"
    assert star.collect() is True
    star.update(world, rng)
    assert star.to_state() is None
    assert star.collect() is False


def test_new_star_is_visible_with_its_public_state():
    star = Star("star-1", 4, 2)
    assert star.id == "star-1"
    assert star.kind == "star"
    assert star.get_position() == (4, 2)
    assert star.to_state() == {"id": "star-1", "kind": "star", "x": 4, "y": 2, "appearance": "star"}


def test_star_is_not_an_enemy():
    star = Star("star-1", 4, 2)
    assert not isinstance(star, BaseEnemy)
    assert star.kind != "enemy"


def test_two_low_draws_hide_then_reveal_the_star():
    star, world = Star("star-1", 4, 2), FakeWorld()
    star.update(world, HIDE)
    assert star.to_state() is None
    star.update(world, HIDE)
    assert star.to_state() is not None


def test_high_draw_keeps_visibility():
    star, world = Star("star-1", 4, 2), FakeWorld()
    star.update(world, KEEP)
    assert star.to_state() is not None
    star.update(world, HIDE)
    star.update(world, KEEP)
    assert star.to_state() is None        # stays hidden too


def test_exactly_one_half_does_not_toggle():
    star = Star("star-1", 4, 2)
    star.update(FakeWorld(), FixedRandom(0.5))
    assert star.to_state() is not None


def test_star_never_moves_and_ignores_the_world():
    star, world = Star("star-1", 4, 2), FakeWorld()
    for rng in (HIDE, KEEP, HIDE, HIDE):
        star.update(world, rng)
        assert star.get_position() == (4, 2)
    assert world.queries == []


def test_hidden_star_cannot_be_collected_until_it_reappears():
    star, world = Star("star-1", 4, 2), FakeWorld()
    star.update(world, HIDE)
    assert star.collect() is False
    star.update(world, HIDE)
    assert star.collect() is True


def test_star_is_collected_only_once():
    star = Star("star-1", 4, 2)
    assert star.collect() is True
    assert star.to_state() is None
    assert star.collect() is False


def test_collected_star_never_reappears():
    star, world = Star("star-1", 4, 2), FakeWorld()
    star.collect()
    for _ in range(4):
        star.update(world, HIDE)
        assert star.to_state() is None
        assert star.collect() is False


def test_modifying_the_exported_state_does_not_change_the_star():
    star = Star("star-1", 4, 2)
    state = star.to_state()
    state["x"] = 99
    state["appearance"] = "enemy.chaser"
    assert star.get_position() == (4, 2)
    assert star.to_state()["appearance"] == "star"


def test_stars_are_independent():
    first, second = Star("star-1", 4, 2), Star("star-2", 5, 2)
    first.update(FakeWorld(), HIDE)
    assert first.collect() is False
    assert second.to_state() is not None
    assert second.collect() is True
