import ast
from pathlib import Path

import pytest

from gridworld.s4 import turn_system
from gridworld.s4.enemies import HorizontalEnemy
from gridworld.s4.invincibility import Invincibility
from gridworld.s4.star import Star
from gridworld.s4.turn_system import advance_phase, collect_at_player, resolve_contacts
from testing.s4_fakes import FakeActor, FakeInvincibility, FakeWorld, FixedRandom


class CountingInvincibility(FakeInvincibility):
    """Counts tick() calls, even when the duration is already zero."""
    def __init__(self, remaining=0):
        super().__init__(remaining)
        self.ticks = 0

    def tick(self):
        self.ticks += 1
        super().tick()


class ScriptedPlayerWorld(FakeWorld):
    """Gives a scripted player position per call, then keeps the last one."""
    def __init__(self, *positions):
        super().__init__(player=positions[-1])
        self.script = list(positions)

    def get_player_position(self):
        if self.script:
            return self.script.pop(0)
        return self.player


# --- Supplied examples ---------------------------------------------------------------

def test_last_protected_phase_eliminates_an_enemy_that_moves_into_player():
    enemy = FakeActor("e-1", 2, 2, delta=(1, 0))
    actors = [enemy]
    world = FakeWorld(player=(3, 2))
    effect = FakeInvincibility(remaining=1)
    result = advance_phase(actors, world, effect, FixedRandom())
    assert result["status"] == "playing"
    assert result["actors"] is actors
    assert actors == []
    assert enemy.calls == 1
    assert effect.remaining == 0


def test_collect_only_once():
    star = FakeActor("star-1", 2, 2, kind="star")
    effect = FakeInvincibility()
    world = FakeWorld(player=(2, 2))
    collect_at_player([star], world, effect)
    assert effect.remaining == 5
    effect.tick()
    collect_at_player([star], world, effect)
    assert effect.remaining == 4


# --- collect_at_player ---------------------------------------------------------------

def test_hidden_star_on_player_is_not_collected():
    star = FakeActor("star-1", 2, 2, kind="star", visible=False)
    effect = FakeInvincibility()
    collect_at_player([star], FakeWorld(player=(2, 2)), effect)
    assert effect.remaining == 0
    assert star.collected is False


def test_star_on_another_cell_is_not_collected():
    star = FakeActor("star-1", 4, 2, kind="star")
    effect = FakeInvincibility()
    collect_at_player([star], FakeWorld(player=(2, 2)), effect)
    assert effect.remaining == 0
    assert star.collected is False


def test_enemy_on_player_is_never_collected():
    enemy = FakeActor("e-1", 2, 2)
    effect = FakeInvincibility()
    collect_at_player([enemy], FakeWorld(player=(2, 2)), effect)
    assert effect.remaining == 0
    assert enemy.collected is False


def test_second_star_replaces_the_duration_with_five():
    star = FakeActor("star-2", 2, 2, kind="star")
    effect = FakeInvincibility(remaining=2)
    collect_at_player([star], FakeWorld(player=(2, 2)), effect)
    assert effect.remaining == 5


def test_collecting_neither_updates_actors_nor_ticks():
    star = FakeActor("star-1", 2, 2, kind="star")
    enemy = FakeActor("e-1", 5, 4)
    effect = CountingInvincibility()
    collect_at_player([star, enemy], FakeWorld(player=(2, 2)), effect)
    assert star.calls == enemy.calls == 0
    assert effect.ticks == 0
    assert (enemy.x, enemy.y) == (5, 4)


# --- resolve_contacts ----------------------------------------------------------------

def test_unprotected_enemy_contact_loses_and_keeps_the_list():
    enemy = FakeActor("e-1", 2, 2)
    actors = [enemy]
    result = resolve_contacts(actors, FakeWorld(player=(2, 2)), FakeInvincibility())
    assert result["status"] == "lost"
    assert result["actors"] is actors
    assert actors == [enemy]


def test_protected_contact_removes_only_colliding_enemies_in_place():
    hit = FakeActor("e-1", 2, 2)
    other = FakeActor("e-2", 5, 4)
    star = FakeActor("star-1", 2, 2, kind="star")
    actors = [hit, other, star]
    shared = actors
    effect = FakeInvincibility(remaining=3)
    result = resolve_contacts(actors, FakeWorld(player=(2, 2)), effect)
    assert result["status"] == "playing"
    assert result["actors"] is shared
    assert shared == [other, star]
    assert effect.remaining == 3


def test_star_on_player_never_causes_defeat():
    star = FakeActor("star-1", 2, 2, kind="star")
    actors = [star]
    result = resolve_contacts(actors, FakeWorld(player=(2, 2)), FakeInvincibility())
    assert result["status"] == "playing"
    assert actors == [star]


def test_resolving_contacts_neither_updates_nor_ticks():
    enemy = FakeActor("e-1", 5, 4)
    effect = CountingInvincibility(remaining=2)
    result = resolve_contacts([enemy], FakeWorld(player=(2, 2)), effect)
    assert result["status"] == "playing"
    assert enemy.calls == 0
    assert effect.ticks == 0
    assert effect.remaining == 2


# --- advance_phase -------------------------------------------------------------------

def test_initial_contact_loses_before_any_update_and_without_tick():
    on_player = FakeActor("e-1", 2, 2)
    away = FakeActor("e-2", 5, 4)
    effect = CountingInvincibility()
    result = advance_phase([on_player, away], FakeWorld(player=(2, 2)), effect, FixedRandom())
    assert result["status"] == "lost"
    assert on_player.calls == away.calls == 0
    assert effect.ticks == 0


def test_protected_initial_contact_removes_the_enemy_before_it_can_move():
    enemy = FakeActor("e-1", 2, 2)
    actors = [enemy]
    effect = FakeInvincibility(remaining=2)
    result = advance_phase(actors, FakeWorld(player=(2, 2)), effect, FixedRandom())
    assert result["status"] == "playing"
    assert actors == []
    assert enemy.calls == 0
    assert effect.remaining == 1


def test_enemy_moving_into_player_loses_and_stops_the_phase():
    mover = FakeActor("e-1", 2, 2, delta=(1, 0))
    later = FakeActor("e-2", 5, 4)
    effect = CountingInvincibility()
    actors = [later, mover]
    result = advance_phase(actors, FakeWorld(player=(3, 2)), effect, FixedRandom())
    assert result["status"] == "lost"
    assert result["actors"] is actors
    assert mover.calls == 1
    assert later.calls == 0
    assert effect.ticks == 0


def test_phase_continues_after_a_protected_elimination():
    mover = FakeActor("e-1", 2, 2, delta=(1, 0))
    later = FakeActor("e-2", 5, 4, delta=(0, 1))
    actors = [mover, later]
    effect = FakeInvincibility(remaining=3)
    result = advance_phase(actors, FakeWorld(player=(3, 2)), effect, FixedRandom())
    assert result["status"] == "playing"
    assert actors == [later]
    assert mover.calls == later.calls == 1
    assert (later.x, later.y) == (5, 5)
    assert effect.remaining == 2


def test_actors_are_updated_once_each_in_id_order():
    c = FakeActor("c", 1, 5)
    a = FakeActor("a", 1, 1)
    b = FakeActor("b", 1, 3)
    actors = [c, a, b]
    world = FakeWorld(player=(7, 5))
    advance_phase(actors, world, FakeInvincibility(), FixedRandom())
    assert [actor_id for actor_id, _, _ in world.queries] == ["a", "b", "c"]
    assert a.calls == b.calls == c.calls == 1
    assert actors == [c, a, b]


def test_enemy_removed_before_its_turn_is_not_updated():
    first = FakeActor("a", 1, 1, delta=(0, 1))
    second = FakeActor("b", 5, 4)
    actors = [first, second]
    world = ScriptedPlayerWorld((7, 5), (5, 4))
    effect = FakeInvincibility(remaining=3)
    result = advance_phase(actors, world, effect, FixedRandom())
    assert result["status"] == "playing"
    assert actors == [first]
    assert first.calls == 1
    assert second.calls == 0
    assert effect.remaining == 2


def test_invisible_star_is_still_updated():
    star = FakeActor("star-1", 4, 4, kind="star", visible=False)
    advance_phase([star], FakeWorld(player=(1, 1)), FakeInvincibility(), FixedRandom())
    assert star.calls == 1


def test_star_under_the_player_is_neither_collected_nor_fatal_during_a_phase():
    star = FakeActor("star-1", 2, 2, kind="star")
    actors = [star]
    effect = FakeInvincibility()
    result = advance_phase(actors, FakeWorld(player=(2, 2)), effect, FixedRandom())
    assert result["status"] == "playing"
    assert actors == [star]
    assert star.collected is False
    assert effect.remaining == 0


@pytest.mark.parametrize("remaining, expected", [(3, 2), (0, 0)])
def test_empty_phase_still_ticks_once(remaining, expected):
    actors = []
    effect = CountingInvincibility(remaining)
    result = advance_phase(actors, FakeWorld(), effect, FixedRandom())
    assert result == {"actors": actors, "status": "playing"}
    assert result["actors"] is actors
    assert effect.ticks == 1
    assert effect.remaining == expected


def test_complete_phase_ticks_exactly_once():
    actors = [FakeActor("e-1", 1, 1), FakeActor("star-1", 4, 4, kind="star")]
    effect = CountingInvincibility(remaining=5)
    advance_phase(actors, FakeWorld(player=(7, 5)), effect, FixedRandom())
    assert effect.ticks == 1
    assert effect.remaining == 4


def test_phase_never_moves_the_player():
    world = FakeWorld(player=(3, 2))
    advance_phase([FakeActor("e-1", 5, 4)], world, FakeInvincibility(), FixedRandom())
    assert world.player == (3, 2)


# --- With the real classes of S4-01 and S4-02 ---------------------------------------

def test_real_star_effect_and_enemy_work_with_the_turn_system():
    star = Star("star-1", 3, 2)
    enemy = HorizontalEnemy("h-1", 2, 2)
    actors = [enemy, star]
    world = FakeWorld(player=(3, 2))
    effect = Invincibility()
    collect_at_player(actors, world, effect)
    assert effect.remaining == 5
    result = advance_phase(actors, world, effect, FixedRandom())
    assert result["status"] == "playing"
    assert actors == [star]
    assert star.to_state() is None
    assert effect.remaining == 4


def test_turn_system_imports_only_the_contracts():
    tree = ast.parse(Path(turn_system.__file__).read_text(encoding="utf-8"))
    modules = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    modules |= {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import)
                for alias in node.names}
    assert modules <= {"typing", "gridworld.s4.contracts"}
