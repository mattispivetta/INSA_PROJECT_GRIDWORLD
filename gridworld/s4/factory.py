"""PR 3: constructors can be injected while the other PRs are unfinished."""
from collections.abc import Callable, Mapping
from gridworld.s4.contracts import TurnActor, WorldView

ActorConstructor = Callable[[str, int, int], TurnActor]


def create_actor(data: dict, constructors: Mapping[str, ActorConstructor]) -> TurnActor:
    """Create a new actor from the given data, using the appropriate constructor."""
    kind = data["type"]
    if kind not in constructors:
        raise ValueError(f"PR 3: unknown actor type {kind!r}")
    constructor = constructors[kind]
    return constructor(data["id"], data["x"], data["y"])


def load_actors(data: list[dict], world: WorldView,
                constructors: Mapping[str, ActorConstructor]) -> list[TurnActor]:
    """Create a list of actors from the given data, using the appropriate constructors."""
    return [create_actor(actor_data, constructors) for actor_data in data]
