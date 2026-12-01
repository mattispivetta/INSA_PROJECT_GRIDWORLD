"""PR 4: test independently of Engine with the supplied doubles."""
from typing import Literal, TypedDict, cast

from gridworld.s4.contracts import (Collectible, InvincibilityEffect, RandomSource,
                                    TurnActor, WorldView)


class PhaseResult(TypedDict):
    actors: list[TurnActor]
    status: Literal["playing", "lost"]


def collect_at_player(actors: list[TurnActor], world: WorldView,
                      effect: InvincibilityEffect) -> None:
    """Collect the visible stars on the player's cell; a success activates five phases."""
    player = world.get_player_position()
    for actor in actors:
        if actor.kind == "star" and actor.get_position() == player:
            if cast(Collectible, actor).collect():
                effect.activate(5)


def resolve_contacts(actors: list[TurnActor], world: WorldView,
                     effect: InvincibilityEffect) -> PhaseResult:
    """An enemy on the player's cell loses the game, or is removed while protected."""
    player = world.get_player_position()
    colliding = [actor for actor in actors
                 if actor.kind == "enemy" and actor.get_position() == player]
    if colliding and effect.remaining == 0:
        return {"actors": actors, "status": "lost"}
    if colliding:
        actors[:] = [actor for actor in actors if actor not in colliding]
    return {"actors": actors, "status": "playing"}


def advance_phase(actors: list[TurnActor], world: WorldView,
                  effect: InvincibilityEffect, rng: RandomSource) -> PhaseResult:
    """Update each actor once by id, resolve contacts around each move, then tick once."""
    result = resolve_contacts(actors, world, effect)
    if result["status"] == "lost":
        return result
    for actor in sorted(actors, key=lambda actor: actor.id):
        if actor not in actors:
            continue
        actor.update(world, rng)
        result = resolve_contacts(actors, world, effect)
        if result["status"] == "lost":
            return result
    effect.tick()
    return {"actors": actors, "status": "playing"}
