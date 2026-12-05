"""PR 3: constructors can be injected while the other PRs are unfinished."""
from collections.abc import Callable, Mapping
from gridworld.s4.contracts import Position, TurnActor, WorldView

ActorConstructor = Callable[[str, int, int], TurnActor]

FIELDS = {"type", "id", "x", "y"}
ACTOR_TYPES = ("horizontal", "vertical", "chaser", "star")
RESERVED_IDS = ("player-1", "sphinx-1")


def check_entry(data: object, constructors: Mapping[str, ActorConstructor]
                ) -> tuple[ActorConstructor, str, int, int]:
    """Validate one actor entry; return its constructor and (id, x, y)."""
    if not isinstance(data, dict):
        raise ValueError(f"PR 3: an actor must be a dictionary, not {type(data).__name__}")
    if set(data) != FIELDS:
        missing = sorted(FIELDS - set(data))
        extra = sorted(str(key) for key in set(data) - FIELDS)
        raise ValueError("PR 3: an actor needs exactly type, id, x and y "
                         f"(missing: {missing}, unexpected: {extra})")
    kind = data["type"]
    if not isinstance(kind, str) or kind not in ACTOR_TYPES:
        raise ValueError(f"PR 3: unknown actor type {kind!r}, "
                         f"expected one of {', '.join(ACTOR_TYPES)}")
    if kind not in constructors:
        raise ValueError(f"PR 3: no constructor given for actor type {kind!r}")
    actor_id = data["id"]
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise ValueError(f"PR 3: an actor id must be a nonblank string, not {actor_id!r}")
    if actor_id in RESERVED_IDS:
        raise ValueError(f"PR 3: the id {actor_id!r} is reserved")
    x, y = data["x"], data["y"]
    if type(x) is not int or type(y) is not int:   # True/False are not coordinates
        raise ValueError(f"PR 3: the coordinates of {actor_id!r} must be integers, "
                         f"not {x!r} and {y!r}")
    return constructors[kind], actor_id, x, y


def create_actor(data: dict, constructors: Mapping[str, ActorConstructor]) -> TurnActor:
    """Create a new actor from the given data, using the appropriate constructor."""
    constructor, actor_id, x, y = check_entry(data, constructors)
    return constructor(actor_id, x, y)


def load_actors(data: list[dict], world: WorldView,
                constructors: Mapping[str, ActorConstructor]) -> list[TurnActor]:
    """Check the whole list first, then create new actors in the same order."""
    if not isinstance(data, list):
        raise ValueError(f"PR 3: actors must be a list, not {type(data).__name__}")
    player = world.get_player_position()
    ids: set[str] = set()
    positions: set[Position] = set()
    for entry in data:
        _, actor_id, x, y = check_entry(entry, constructors)
        if actor_id in ids:
            raise ValueError(f"PR 3: the id {actor_id!r} is used twice")
        if (x, y) in positions:
            raise ValueError(f"PR 3: two actors start on ({x}, {y})")
        if (x, y) == tuple(player):
            raise ValueError(f"PR 3: {actor_id!r} cannot start on the player at ({x}, {y})")
        if not world.can_enter(actor_id, x, y):
            raise ValueError(f"PR 3: {actor_id!r} cannot start on ({x}, {y}): "
                             "wall, exit or outside the map")
        ids.add(actor_id)
        positions.add((x, y))
    return [create_actor(entry, constructors) for entry in data]
