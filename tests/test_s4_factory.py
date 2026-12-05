import ast
import copy
import json
from pathlib import Path

import pytest

from gridworld.models.level import Level
from gridworld.models.player import Player
from gridworld.s4.enemies import ChaserEnemy, HorizontalEnemy, VerticalEnemy
from gridworld.s4.factory import create_actor, load_actors
from gridworld.s4.star import Star
from gridworld.s4.world import ActorWorld
from testing.s4_fakes import FakeWorld, recording_constructor

TYPES = ("horizontal", "vertical", "chaser", "star")
EXAMPLE_MAP = "testing/s4-room.json"


def recording_constructors(calls):
    """One recording constructor per allowed type, all sharing the same call list."""
    return {kind: recording_constructor(calls) for kind in TYPES}


def entry(kind="horizontal", actor_id="h-1", x=2, y=3):
    return {"type": kind, "id": actor_id, "x": x, "y": y}


# --- create_actor : une entrée valide -------------------------------------------

def test_factory_passes_arguments_without_real_enemy_classes():
    calls = []
    constructors = {"horizontal": recording_constructor(calls)}
    data = {"type": "horizontal", "id": "h-1", "x": 2, "y": 3}
    first = create_actor(data, constructors)
    second = create_actor(data, constructors)
    assert calls == [("h-1", 2, 3), ("h-1", 2, 3)]
    assert first is not second
    assert first.get_position() == (2, 3)


@pytest.mark.parametrize("kind", TYPES)
def test_each_allowed_type_uses_its_own_constructor(kind):
    chosen, other = [], []
    constructors = {name: recording_constructor(chosen if name == kind else other)
                    for name in TYPES}
    create_actor(entry(kind, f"{kind}-1", 4, 5), constructors)
    assert chosen == [(f"{kind}-1", 4, 5)]
    assert other == []


def test_create_actor_does_not_change_the_entry():
    data = entry()
    before = copy.deepcopy(data)
    create_actor(data, {"horizontal": recording_constructor([])})
    assert data == before


# --- create_actor : entrées refusées ---------------------------------------------

INVALID_ENTRIES = {
    "not a dictionary": ["horizontal", "h-1", 2, 3],
    "None": None,
    "missing field": {"type": "horizontal", "id": "h-1", "x": 2},
    "extra field": {**entry(), "speed": 2},
    "unknown type": entry(kind="dragon"),
    "type is not text": entry(kind=7),
    "type is a list": entry(kind=["horizontal"]),
    "empty id": entry(actor_id=""),
    "blank id": entry(actor_id="   "),
    "id is not text": entry(actor_id=7),
    "id is None": entry(actor_id=None),
    "reserved player id": entry(actor_id="player-1"),
    "reserved sphinx id": entry(actor_id="sphinx-1"),
    "x is text": entry(x="2"),
    "x is a float": entry(x=2.0),
    "x is True": entry(x=True),
    "y is False": entry(y=False),
    "y is None": entry(y=None),
}


@pytest.mark.parametrize("data", INVALID_ENTRIES.values(), ids=INVALID_ENTRIES.keys())
def test_invalid_entry_is_refused_before_any_construction(data):
    calls = []
    with pytest.raises(ValueError):
        create_actor(data, recording_constructors(calls))
    assert calls == []


def test_allowed_type_without_constructor_is_refused():
    calls = []
    with pytest.raises(ValueError, match="star"):
        create_actor(entry(kind="star"), {"horizontal": recording_constructor(calls)})
    assert calls == []


def test_type_outside_the_allowed_list_is_refused_even_with_a_constructor():
    calls = []
    with pytest.raises(ValueError, match="dragon"):
        create_actor(entry(kind="dragon"), {"dragon": recording_constructor(calls)})
    assert calls == []


# --- load_actors : listes valides ------------------------------------------------

def test_empty_list_gives_no_actor():
    calls = []
    assert load_actors([], FakeWorld(), recording_constructors(calls)) == []
    assert calls == []


def test_valid_list_creates_actors_in_order():
    calls = []
    world = FakeWorld()
    data = [entry("horizontal", "enemy-h", 2, 3), entry("star", "star-1", 4, 1)]
    actors = load_actors(data, world, recording_constructors(calls))
    assert calls == [("enemy-h", 2, 3), ("star-1", 4, 1)]
    assert [actor.get_position() for actor in actors] == [(2, 3), (4, 1)]
    assert ("enemy-h", 2, 3) in world.queries and ("star-1", 4, 1) in world.queries


def test_each_load_creates_new_objects():
    constructors = recording_constructors([])
    data = [entry("horizontal", "enemy-h", 2, 3)]
    first = load_actors(data, FakeWorld(), constructors)
    second = load_actors(data, FakeWorld(), constructors)
    assert first is not second
    assert first[0] is not second[0]


def test_load_changes_neither_the_json_nor_the_world():
    data = [entry("horizontal", "enemy-h", 2, 3), entry("star", "star-1", 4, 1)]
    before = copy.deepcopy(data)
    world = FakeWorld(blocked={(7, 1)})
    load_actors(data, world, recording_constructors([]))
    assert data == before
    assert world.player == (1, 1)
    assert world.blocked == {(7, 1)}


# --- load_actors : listes refusées -----------------------------------------------

@pytest.mark.parametrize("data", [
    {"actors": []},
    (entry(),),
    entry(),
    None,
    "[]",
], ids=["whole map", "tuple", "single entry", "None", "text"])
def test_actors_must_be_a_list(data):
    with pytest.raises(ValueError):
        load_actors(data, FakeWorld(), recording_constructors([]))


INVALID_LISTS = {
    "duplicate id": [entry("horizontal", "enemy-1", 2, 3), entry("star", "enemy-1", 4, 1)],
    "same cell": [entry("horizontal", "enemy-h", 2, 3), entry("star", "star-1", 2, 3)],
    "player cell": [entry("star", "star-1", 1, 1)],
    "wall": [entry("horizontal", "enemy-h", 0, 3)],
    "outside the map": [entry("horizontal", "enemy-h", 20, 20)],
    "negative coordinates": [entry("horizontal", "enemy-h", -1, 2)],
    "reserved exit": [entry("vertical", "enemy-v", 7, 1)],
    "bad entry inside": [entry("horizontal", "enemy-h", 2, 3), entry(x=True)],
}


@pytest.mark.parametrize("data", INVALID_LISTS.values(), ids=INVALID_LISTS.keys())
def test_invalid_list_is_refused_before_any_construction(data):
    calls = []
    world = FakeWorld(blocked={(7, 1)}, player=(1, 1))
    with pytest.raises(ValueError):
        load_actors(data, world, recording_constructors(calls))
    assert calls == []


# --- intégration avec la carte d'exemple et les vraies classes --------------------

REAL_CONSTRUCTORS = {"horizontal": HorizontalEnemy, "vertical": VerticalEnemy,
                     "chaser": ChaserEnemy, "star": Star}


def example_world():
    level = Level.load(EXAMPLE_MAP)
    return ActorWorld(level, Player(*level.get_start()), [])


def test_example_map_builds_the_real_actors():
    data = json.loads(Path(EXAMPLE_MAP).read_text(encoding="utf-8"))["actors"]
    actors = load_actors(data, example_world(), REAL_CONSTRUCTORS)
    assert [type(actor) for actor in actors] == [HorizontalEnemy, VerticalEnemy,
                                                ChaserEnemy, Star]
    assert [(actor.id, actor.get_position()) for actor in actors] == [
        ("enemy-h", (2, 3)), ("enemy-v", (7, 3)), ("enemy-c", (5, 5)), ("star-1", (2, 1))]
    assert [actor.kind for actor in actors] == ["enemy", "enemy", "enemy", "star"]


@pytest.mark.parametrize("x, y", [(1, 1), (7, 1), (0, 0), (4, 3)],
                         ids=["start", "exit", "corner wall", "inner wall"])
def test_real_world_refuses_start_exit_and_walls(x, y):
    with pytest.raises(ValueError):
        load_actors([entry("star", "star-1", x, y)], example_world(), REAL_CONSTRUCTORS)


# --- pas d'eval ni d'import calculé -----------------------------------------------

def test_factory_uses_no_eval_and_no_computed_import():
    tree = ast.parse(Path("gridworld/s4/factory.py").read_text(encoding="utf-8"))
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    assert not names & {"eval", "exec", "__import__", "getattr", "globals", "importlib"}
    modules = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    plain = [node for node in ast.walk(tree) if isinstance(node, ast.Import)]
    assert modules == {"collections.abc", "gridworld.s4.contracts"}
    assert plain == []
