from gridworld.controllers.controller import Controller
from gridworld.engine import Engine
from gridworld.models.level import Level
from gridworld.s4.enemies import ChaserEnemy
from gridworld.web_support import FakeSphinx

ROOM = ["#########",
        "#.......#",
        "#.......#",
        "#.......#",
        "#########"]


class NoInput:
    def read_key(self):
        raise AssertionError("The test calls apply_action directly")


class NoView:
    def start(self):
        pass

    def update_render(self, state):
        raise AssertionError("No rendering is needed in this test")

    def close(self):
        pass


def actor(kind, actor_id, x, y):
    return {"type": kind, "id": actor_id, "x": x, "y": y}


def make_engine(actors, start=(1, 1), exit=(7, 3), sphinx=False):
    data = {"id": "test-room", "grid": ROOM, "start": {"x": start[0], "y": start[1]},
            "exit": {"x": exit[0], "y": exit[1]}, "sphinx": sphinx, "actors": actors}
    return Engine(Level(data), Controller(NoInput()), NoView())


def positions(engine):
    return {a.id: a.get_position() for a in engine.actors}


# --- carte d'exemple et anciennes cartes ---------------------------------------

def test_s4_map_can_still_be_won():
    engine = Engine(Level.load("levels/s4-room.json"), Controller(NoInput()), NoView())
    assert len(engine.actors) == 4
    before = engine.get_state()
    assert engine.get_state() == before  # Reading never advances a turn.
    for _ in range(6):
        engine.apply_action("east")
    state = engine.get_state()
    assert state["status"] == "won"
    assert state["turn"] == 6
    assert state["entities"][-1]["id"] == "player-1"
    engine.apply_action("wait")
    assert engine.get_state() == state


def test_old_map_has_no_actor_and_the_same_state():
    engine = Engine(Level.load("levels/n0.json"), Controller(NoInput()), NoView())
    assert engine.actors == []
    state = engine.get_state()
    assert state["extras"] == {}
    assert [e["appearance"] for e in state["entities"]] == ["player"]


def test_level_returns_independent_copies_of_actor_specs():
    data = {"id": "t", "grid": ROOM, "start": {"x": 1, "y": 1}, "exit": {"x": 7, "y": 3},
            "actors": [actor("star", "star-1", 2, 1)]}
    level = Level(data)
    data["actors"][0]["x"] = 5
    specs = level.get_actor_specs()
    specs[0]["x"] = 6
    assert level.get_actor_specs() == [actor("star", "star-1", 2, 1)]
    del data["actors"]
    assert Level(data).get_actor_specs() == []


def test_two_engines_share_neither_actors_nor_random():
    specs = [actor("horizontal", "enemy-h", 3, 3)]
    first, second = make_engine(specs), make_engine(specs)
    assert first.actors is not second.actors
    assert first.actors[0] is not second.actors[0]
    assert first.rng is not second.rng
    first.apply_action("wait")
    assert positions(second) == {"enemy-h": (3, 3)}


# --- une action du joueur, puis une seule phase ---------------------------------

def test_wait_advances_enemies_exactly_once():
    engine = make_engine([actor("horizontal", "enemy-h", 3, 3)])
    engine.apply_action("wait")
    assert positions(engine) == {"enemy-h": (4, 3)}
    assert engine.get_state()["turn"] == 1


def test_blocked_move_still_advances_enemies_once():
    engine = make_engine([actor("horizontal", "enemy-h", 3, 3)])
    engine.apply_action("north")             # wall: the player stays
    assert engine.player.get_position() == (1, 1)
    assert positions(engine) == {"enemy-h": (4, 3)}
    assert engine.get_state()["turn"] == 1


def test_reading_the_state_never_advances_actors():
    engine = make_engine([actor("horizontal", "enemy-h", 3, 3)])
    first = engine.get_state()
    for _ in range(3):
        assert engine.get_state() == first
    assert positions(engine) == {"enemy-h": (3, 3)}


def test_quit_closes_without_moving_enemies():
    engine = make_engine([actor("horizontal", "enemy-h", 3, 3)])
    engine.apply_action("quit")
    assert engine.running is False
    assert positions(engine) == {"enemy-h": (3, 3)}
    assert engine.turn == 0


def test_actors_see_updated_positions_and_never_overlap():
    engine = make_engine([actor("horizontal", "h-1", 2, 1), actor("horizontal", "h-2", 3, 1),
                          actor("vertical", "v-1", 5, 1)], start=(1, 3))
    for _ in range(15):
        engine.apply_action("wait")
        seen = list(positions(engine).values())
        assert len(seen) == len(set(seen))
    assert engine.status == "playing"


# --- étoile et invincibilité ---------------------------------------------------

def test_star_gives_exactly_five_phases_of_protection():
    engine = make_engine([actor("star", "star-1", 2, 1)])
    engine.apply_action("east")
    state = engine.get_state()
    assert state["extras"] == {"invincible_turns": 4}
    assert state["entities"][-1]["appearance"] == "player.invincible"
    assert all(e["id"] != "star-1" for e in state["entities"])
    assert len(engine.actors) == 1            # the collected star stays in the list
    for expected in (3, 2, 1):
        engine.apply_action("wait")
        assert engine.get_state()["extras"] == {"invincible_turns": expected}
    engine.apply_action("wait")
    state = engine.get_state()
    assert state["extras"] == {}
    assert state["entities"][-1]["appearance"] == "player"


def test_waiting_on_a_star_does_not_collect_it():
    engine = make_engine([actor("star", "star-1", 2, 1)])
    engine.actors[0].x, engine.actors[0].y = 1, 1   # a star appears under the player
    engine.apply_action("wait")
    assert engine.player.invincibility.remaining == 0


def test_protected_player_eliminates_an_enemy_that_never_acts_again():
    engine = make_engine([actor("star", "star-1", 2, 1), actor("chaser", "enemy-c", 5, 1)])
    engine.apply_action("east")              # collect the star; the chaser comes closer
    engine.apply_action("wait")
    engine.apply_action("wait")              # the chaser enters the player's cell
    state = engine.get_state()
    assert state["status"] == "playing"
    assert not any(isinstance(a, ChaserEnemy) for a in engine.actors)
    assert all(e["id"] != "enemy-c" for e in state["entities"])
    engine.apply_action("wait")
    assert engine.status == "playing"


# --- défaite ---------------------------------------------------------------------

def test_player_walking_into_an_enemy_loses():
    engine = make_engine([actor("vertical", "enemy-v", 2, 1)])
    engine.apply_action("east")
    state = engine.get_state()
    assert state["status"] == "lost"
    assert state["message"] == "Game over!"
    assert state["turn"] == 1                 # the losing action still counts
    engine.apply_action("wait")
    assert engine.get_state() == state        # a lost game does not move


def test_enemy_walking_into_the_player_loses():
    engine = make_engine([actor("horizontal", "enemy-h", 2, 1)], start=(3, 1))
    engine.apply_action("wait")
    assert engine.status == "lost"
    assert engine.message == "Game over!"


# --- dialogue avec le sphinx -------------------------------------------------------

def test_sphinx_dialogue_does_not_advance_enemies():
    engine = make_engine([actor("horizontal", "enemy-h", 2, 3)], start=(6, 1),
                         exit=(7, 1), sphinx=True)
    engine.sphinx = FakeSphinx("accepted")
    engine.apply_action("east")              # opens the dialogue
    assert engine.interaction is not None
    assert engine.turn == 1
    assert positions(engine) == {"enemy-h": (2, 3)}
    engine.apply_action("wait")              # ignored while the dialogue is open
    assert engine.turn == 1
    engine.apply_sphinx_verdict({"correct": True, "message": "Correct!"})
    assert engine.status == "won"
    assert positions(engine) == {"enemy-h": (2, 3)}
