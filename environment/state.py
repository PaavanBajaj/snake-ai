"""Immutable board state and the seven heading-relative features seen by a learner."""

from dataclasses import dataclass
from typing import Literal

import numpy as np
from numpy.typing import NDArray

Cell = tuple[int, int]
Body = tuple[Cell, ...]
Observation = NDArray[np.int8]


@dataclass(frozen=True, slots=True)
class SnakeState:
    """One turn's board, with a head-first body and an (x, y) heading vector."""

    width: int
    height: int
    body: Body
    heading: Cell
    food: Cell | None

    def relative_headings(self) -> tuple[Cell, Cell, Cell]:
        """Return straight, right, and left vectors in action order. The y axis points down."""
        dx, dy = self.heading
        return self.heading, (-dy, dx), (dy, -dx)

    def attempt(self, heading: Cell) -> tuple[Cell, Literal["wall", "body"] | None]:
        """Find the target and collision cause for a move without changing the board."""
        x, y = self.body[0]
        dx, dy = heading
        target = (x + dx, y + dy)
        if not (0 <= target[0] < self.width and 0 <= target[1] < self.height):
            return target, "wall"
        # Food only spawns on empty cells. Moving into the tail is safe because
        # the tail leaves on that same move. The danger bits use this rule too.
        if target != self.body[-1] and target in self.body:
            return target, "body"
        return target, None

    def observation(self) -> Observation:
        """Return danger straight/right/left, then food ahead/right/behind/left."""
        danger = [self.attempt(heading)[1] is not None for heading in self.relative_headings()]
        ahead = right = 0
        if self.food is not None:
            x, y = self.body[0]
            dx, dy = self.heading
            fx, fy = self.food[0] - x, self.food[1] - y
            # Project onto forward and right. Diagonal food sets two bits.
            ahead = fx * dx + fy * dy
            right = fx * -dy + fy * dx
        return np.array([*danger, ahead > 0, right > 0, ahead < 0, right < 0], dtype=np.int8)
