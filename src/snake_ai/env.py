from dataclasses import dataclass, replace
from operator import index
from typing import Any, Literal

import gymnasium as gym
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


def _headings(heading: Cell) -> tuple[Cell, Cell, Cell]:
    dx, dy = heading
    return heading, (-dy, dx), (dy, -dx)


def _attempt(state: SnakeState, heading: Cell) -> tuple[Cell, Literal["wall", "body"] | None]:
    x, y = state.body[0]
    dx, dy = heading
    target = (x + dx, y + dy)
    if not (0 <= target[0] < state.width and 0 <= target[1] < state.height):
        return target, "wall"
    # Food only spawns on empty cells, so entering the tail always vacates it.
    # Both the danger bits and the actual move check occupancy at that moment.
    if target != state.body[-1] and target in state.body:
        return target, "body"
    return target, None


class SnakeEnv(gym.Env[Observation, np.int64]):
    """Play Snake one cell at a time. Coordinates increase right and down from (0, 0).

    Actions 0, 1, 2 go straight, turn right, and turn left. Observations give
    danger straight/right/left, then food ahead/right/behind/left of the head.
    """

    def __init__(
        self,
        width: int = 10,
        height: int = 10,
        *,
        max_moves_without_food: int | None | Literal["auto"] = "auto",
    ) -> None:
        """Set a no-food move limit. It defaults to 4 × width × height. None disables it."""
        super().__init__()
        width, height = index(width), index(height)
        if width < 4 or height < 2:
            raise ValueError("The board needs at least 4 columns and 2 rows")
        self._width = width
        self._height = height
        if max_moves_without_food == "auto":
            max_moves_without_food = 4 * width * height
        elif max_moves_without_food is not None:
            max_moves_without_food = index(max_moves_without_food)
            if max_moves_without_food < 1:
                raise ValueError("max_moves_without_food must be positive")
        self._max_moves_without_food = max_moves_without_food
        self.action_space = gym.spaces.Discrete(3)
        self.observation_space = gym.spaces.MultiBinary(7)
        self._state: SnakeState | None = None
        self._done = True

    @property
    def state(self) -> SnakeState:
        """Return the last valid board. Its frozen fields and tuples retain their values."""
        if self._state is None:
            raise gym.error.ResetNeeded("Call reset() to start an episode")
        return self._state

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[Observation, dict[str, Any]]:
        """Start a new game and optionally seed its apple placements."""
        super().reset(seed=seed)
        x, y = self._width // 2, self._height // 2
        body = ((x, y), (x - 1, y), (x - 2, y))
        self._state = SnakeState(
            self._width, self._height, body, (1, 0), self._spawn_food(body)
        )
        self._moves = 0
        self._moves_without_food = 0
        self._done = False
        return self._observation(), {"moves": self._moves, "end_reason": None}

    def step(self, action: int | np.int64) -> tuple[Observation, int, bool, bool, dict[str, Any]]:
        """Attempt one move and report its reward, end flags, and updated move count."""
        if self._done:
            raise gym.error.ResetNeeded("Call reset() to start an episode")
        if not self.action_space.contains(action):
            raise ValueError(f"Expected action 0, 1, or 2, got {action!r}")

        state = self.state
        heading = _headings(state.heading)[int(action)]
        target, collision = _attempt(state, heading)
        self._moves += 1  # The fatal attempt counts even though the body stays in place.
        info: dict[str, Any] = {"moves": self._moves, "end_reason": collision}
        if collision is not None:
            info["attempted_cell"] = target
            self._done = True
            return self._observation(), -1, True, False, info

        ate = target == state.food
        body = (target,) + (state.body if ate else state.body[:-1])
        food = self._spawn_food(body) if ate else state.food
        self._state = replace(state, body=body, heading=heading, food=food)
        self._moves_without_food = 0 if ate else self._moves_without_food + 1

        # A full board ends the game. The no-food limit only cuts a live game short.
        terminated = food is None
        truncated = (
            self._max_moves_without_food is not None
            and self._moves_without_food >= self._max_moves_without_food
        )
        if terminated:
            info["end_reason"] = "win"
        elif truncated:
            info["end_reason"] = "no_food"
        self._done = terminated or truncated
        return self._observation(), int(ate), terminated, truncated, info

    def _spawn_food(self, body: Body) -> Cell | None:
        occupied = set(body)
        empty = [
            (x, y)
            for y in range(self._height)
            for x in range(self._width)
            if (x, y) not in occupied
        ]
        return empty[self.np_random.integers(len(empty))] if empty else None

    def _observation(self) -> Observation:
        state = self.state
        x, y = state.body[0]
        dx, dy = state.heading
        danger = [_attempt(state, heading)[1] is not None for heading in _headings(state.heading)]

        ahead = right = 0
        if state.food is not None:
            fx, fy = state.food[0] - x, state.food[1] - y
            # Project the offset onto forward and right. A diagonal has both components.
            ahead = fx * dx + fy * dy
            right = fx * -dy + fy * dx
        return np.array([*danger, ahead > 0, right > 0, ahead < 0, right < 0], dtype=np.int8)
