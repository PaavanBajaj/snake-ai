"""Headless episode logging for a caller-driven Snake game."""

import csv
from os import PathLike
from typing import Any

import gymnasium as gym
import numpy as np

from environment import SnakeEnv
from environment.state import Observation


class EpisodeMonitor(gym.Wrapper[Observation, np.int64, Observation, np.int64]):
    """Pass through SnakeEnv resets and steps and log each completed game to CSV.

    `episode` numbers resets starting at 1. `apples` counts apples eaten,
    `moves` counts attempted moves, and `episode_return` sums step rewards.
    `end_reason` is wall, body, win, or no_food. A reset or close during play
    abandons that episode without writing a row.
    """

    env: SnakeEnv

    def __init__(self, env: SnakeEnv, csv_path: str | PathLike[str]) -> None:
        """Create a new CSV at csv_path. An existing file raises FileExistsError."""
        super().__init__(env)
        self._episode = 0
        # Line buffering makes each completed row available as soon as it is written.
        self._file = open(csv_path, "x", encoding="utf-8", newline="", buffering=1)
        self._writer = csv.writer(self._file)
        self._writer.writerow(("episode", "apples", "moves", "episode_return", "end_reason"))

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[Observation, dict[str, Any]]:
        """Start the next numbered episode and return the game's reset result."""
        self._require_open()
        result = self.env.reset(seed=seed, options=options)
        # Each successful reset starts a new count, even after an abandoned game.
        self._episode += 1
        self._starting_length = len(self.env.state.body)
        self._episode_return = 0
        return result

    def step(self, action: int | np.int64) -> tuple[Observation, int, bool, bool, dict[str, Any]]:
        """Apply the caller's action and log the result when it ends the episode."""
        self._require_open()
        if self._episode == 0:
            raise gym.error.ResetNeeded("Call EpisodeMonitor.reset() to start the first episode")
        result = self.env.step(action)
        _, reward, terminated, truncated, info = result
        self._episode_return += reward
        if terminated or truncated:
            # Only the ending step writes. SnakeEnv counts the fatal attempt in
            # moves even though the body stays on the last valid board.
            apples = len(self.env.state.body) - self._starting_length
            self._writer.writerow(
                (self._episode, apples, info["moves"], self._episode_return, info["end_reason"])
            )
        return result

    def close(self) -> None:
        """Close the CSV and the wrapped game, discarding any unfinished episode."""
        try:
            self._file.close()
        finally:
            super().close()

    def _require_open(self) -> None:
        if self._file.closed:
            raise gym.error.ClosedEnvironmentError("This episode monitor is closed")
