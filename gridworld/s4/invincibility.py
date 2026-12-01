"""PR 2: independently testable effect, later owned by the player."""


class Invincibility:
    def __init__(self):
        self._remaining = 0     # l'attribut caché ; la propriété remaining le lit

    @property
    def remaining(self) -> int:
        return self._remaining

    def activate(self, turns: int = 5) -> None:
        if turns < 0:
            raise ValueError("PR 2: cannot activate for negative duration")
        self._remaining = turns

    def tick(self) -> None:
        if self._remaining > 0:
            self._remaining -= 1
