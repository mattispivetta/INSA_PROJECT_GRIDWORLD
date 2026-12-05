from copy import deepcopy
from random import Random

from gridworld.contracts import Action, JsonState, Renderer
from gridworld.controllers.controller import Controller
from gridworld.models.level import Level
from gridworld.models.player import Player
from gridworld.s4.enemies import ChaserEnemy, HorizontalEnemy, VerticalEnemy
from gridworld.s4.factory import load_actors
from gridworld.s4.star import Star
from gridworld.s4.turn_system import advance_phase, collect_at_player
from gridworld.s4.world import ActorWorld
from gridworld.web_support import new_interaction

CONSTRUCTORS = {
    "horizontal": HorizontalEnemy,
    "vertical": VerticalEnemy,
    "chaser": ChaserEnemy,
    "star": Star,
}


class Engine:
    def __init__(self, level: Level, controller: Controller, renderer: Renderer) -> None:
        self.level = level
        self.controller = controller
        self.renderer = renderer
        self.player = Player(*level.get_start())
        self.status = "playing"
        self.turn = 0
        self.message = ""
        self.running = True
        self.sphinx = None
        self.interaction = None
        self.actors = []                    # live list, shared with ActorWorld
        self.world = ActorWorld(self.level, self.player, self.actors)
        self.rng = Random(0)                # one generator per engine
        self.actors.extend(load_actors(self.level.get_actor_specs(), self.world, CONSTRUCTORS))

    def get_action(self) -> Action | None:
        return self.controller.get_action()

    def apply_action(self, action: Action) -> None:
        if action not in ("north", "east", "south", "west", "wait", "quit"):
            raise ValueError(f"Unknown action: {action}")
        if action == "quit":
            self.running = False
            self.interaction = None
            return
        if self.status != "playing" or self.interaction is not None:
            return

        moves = {"north": (0, -1), "east": (1, 0),
                 "south": (0, 1), "west": (-1, 0)}
        before = self.player.get_position()
        if action in moves:
            x, y = before
            dx, dy = moves[action]
            if self.sphinx is not None and self.level.is_exit(x + dx, y + dy):
                self.start_sphinx_dialogue()
                self.turn += 1
                return
            if self.level.is_walkable(x + dx, y + dy):
                self.player.move_to(x + dx, y + dy)
        self.turn += 1
        if self.player.get_position() != before:
            collect_at_player(self.actors, self.world, self.player.invincibility)
        if self.level.is_exit(*self.player.get_position()):
            self.status = "won"
            self.message = "Victory!"
            return
        result = advance_phase(self.actors, self.world, self.player.invincibility, self.rng)
        if result["status"] == "lost":
            self.status = "lost"
            self.message = "Game over!"

    def start_sphinx_dialogue(self) -> None:
        """Keep the player in place and publish the cached question."""
        self.interaction = new_interaction(self.sphinx)

    def apply_sphinx_verdict(self, verdict: dict) -> None:
        """Apply a checked answer without consuming another turn."""
        if verdict["correct"]:
            exit_guard = self.level.get_sphinx()
            self.player.move_to(exit_guard["x"], exit_guard["y"])
            self.interaction = None
            self.status = "won"
            self.message = "Victory!"
        else:
            self.interaction["status"] = "rejected"
            self.interaction["message"] = verdict["message"]

    def get_state(self) -> JsonState:
        entities = []
        sphinx = self.level.get_sphinx()
        if sphinx is not None:
            entities.append(sphinx)
        for actor in self.actors:
            actor_state = actor.to_state()
            if actor_state is not None:     # an invisible star stays in self.actors
                entities.append(actor_state)
        entities.append(self.player.to_state())   # the player is always drawn last
        extras = {}
        remaining = self.player.invincibility.remaining
        if remaining > 0:
            extras["invincible_turns"] = remaining
        return {
            "level": self.level.to_state(),
            "entities": entities,
            "player_id": "player-1",
            "status": self.status,
            "turn": self.turn,
            "message": self.message,
            "interaction": deepcopy(self.interaction),
            "extras": extras,
        }

    def render(self, json_state: JsonState) -> None:
        self.renderer.update_render(json_state)

    def run(self) -> None:
        self.render(self.get_state())
        while self.running:
            action = self.get_action()
            if action is not None:
                self.apply_action(action)
                if self.running:
                    self.render(self.get_state())
