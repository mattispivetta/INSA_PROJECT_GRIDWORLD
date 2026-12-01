"""PR 2: independent class; do not inherit BaseEnemy."""
from gridworld.s4.contracts import Position, RandomSource, WorldView
from gridworld.contracts import EntityState


class Star:
    kind = "star"

    def __init__(self, actor_id: str, x: int, y: int):
        self.id = actor_id          # exigé par le protocole TurnActor, comme pour les ennemis
        self.x = x
        self.y = y
        self.visible = True         # visible au départ
        self.collected = False      # pas encore ramassée

    def get_position(self) -> Position:
        return (self.x, self.y)

    def update(self, world: WorldView, rng: RandomSource) -> None:
        """Toggle visibility with probability 1/2; a collected star never changes."""
        if not(self.collected) and rng.random() < 0.5:    # strictement < 0.5 : exactement 0.5 ne bascule pas et pas collectée
            self.visible = not self.visible

    def to_state(self) -> EntityState | None:
        """Return a fresh public state, or None while the star is invisible."""
        if not self.visible:
            return None
        return {"id": self.id, "kind": self.kind, "x": self.x, "y": self.y,
                "appearance": "star"}

    def collect(self) -> bool:
        """Return True if the star was visible and is now collected; otherwise return False."""
        if self.visible and not self.collected:
            self.collected = True
            self.visible = False    # ramassée : elle disparaît pour toujours
            return True
        else:
            return False
