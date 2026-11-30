"""Log a caller-driven Snake run and optionally watch selected episodes."""

import csv
from collections.abc import Iterable
from operator import index
from os import PathLike
from typing import TYPE_CHECKING, Any

import gymnasium as gym
import numpy as np

from environment import SnakeEnv
from environment.state import Observation
from .history import ScoreHistory

if TYPE_CHECKING:
    from .dashboard import Dashboard


class EpisodeMonitor(gym.Wrapper[Observation, np.int64, Observation, np.int64]):
    """Pass through SnakeEnv resets and steps and log each completed game to CSV.

    `episode` numbers resets starting at 1. `apples` counts apples eaten,
    `moves` counts attempted moves, and `episode_return` sums step rewards.
    `end_reason` is wall, body, win, no_food, or step_limit. A reset or close during play
    abandons that episode without writing a row.
    """

    env: SnakeEnv

    def __init__(
        self, env: SnakeEnv, csv_path: str | PathLike[str] | None = None, *,
        watch_every: int | None = None, hold_on_loss: bool = False,
        previous_scores: Iterable[tuple[int, int]] = (),
    ) -> None:
        """Optionally write a new CSV or watch episodes, continuing a trainer's prior scores."""
        super().__init__(env)
        self._watch_every = None if watch_every is None else index(watch_every)
        self._hold_on_loss = hold_on_loss
        if self._watch_every is not None and self._watch_every < 1:
            raise ValueError("watch_every must be positive")
        self._viewer: Dashboard | None = None
        self._history = ScoreHistory()
        self._episode = 0
        self._starting_length: int | None = None
        for episode, apples in previous_scores:
            self._history.add(episode, apples)
            self._episode = episode
        self._closed = False
        # Line buffering makes each completed row available as soon as it is written.
        self._file = (
            open(csv_path, "x", encoding="utf-8", newline="", buffering=1)
            if csv_path is not None else None
        )
        self._writer = csv.writer(self._file) if self._file is not None else None
        if self._writer is not None:
            self._writer.writerow(("episode", "apples", "moves", "episode_return", "end_reason"))

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[Observation, dict[str, Any]]:
        """Start the next numbered episode and return the game's reset result."""
        self._require_open()
        self._check_window()
        result = self.env.reset(seed=seed, options=options)
        # Each successful reset starts a new count, even after an abandoned game.
        self._episode += 1
        self._starting_length = len(self.env.state.body)
        self._episode_return = 0
        # Reset numbers start at one, so interval 50 first opens a window at 50.
        if self._watch_every is not None and self._episode % self._watch_every == 0:
            if self._viewer is None:
                from .dashboard import Dashboard  # Logging-only runs never import Pygame.

                self._viewer = Dashboard()
            self._viewer.present(self.env.state, result[1], self._episode, 0, self._history)
        else:
            self._close_viewer()
        return result

    def step(self, action: int | np.int64) -> tuple[Observation, int, bool, bool, dict[str, Any]]:
        """Apply the caller's action and log the result when it ends the episode."""
        self._require_open()
        self._check_window()
        if self._starting_length is None:
            raise gym.error.ResetNeeded("Call EpisodeMonitor.reset() to start the first episode")
        result = self.env.step(action)
        _, reward, terminated, truncated, info = result
        self._episode_return += reward
        apples = len(self.env.state.body) - self._starting_length
        if terminated or truncated:
            # Only the ending step writes. SnakeEnv counts the fatal attempt in
            # moves even though the body stays on the last valid board.
            if self._writer is not None:
                self._writer.writerow(
                    (self._episode, apples, info["moves"], self._episode_return, info["end_reason"])
                )
            if self._watch_every is not None:
                self._history.add(self._episode, apples)
        # The board follows every live move. The chart gains a score only at completion.
        if self._viewer is not None:
            self._viewer.present(self.env.state, info, self._episode, apples, self._history)
            if self._hold_on_loss and info["end_reason"] in ("wall", "body"):
                self._viewer.wait_after_loss()
                self._close_viewer()
        return result

    def _close_viewer(self) -> None:
        if self._viewer is not None:
            self._viewer.close()
            self._viewer = None

    def _check_window(self) -> None:
        if self._viewer is not None and self._viewer.close_requested():
            # A window close ends all future viewings. The caller still owns a live
            # environment and needs the CSV row for the game currently on screen.
            self._close_viewer()
            self._watch_every = None
            self._history = ScoreHistory()

    def close(self) -> None:
        """Close the CSV and the wrapped game, discarding any unfinished episode."""
        self._close_viewer()
        self._closed = True
        try:
            if self._file is not None:
                self._file.close()
        finally:
            super().close()

    def _require_open(self) -> None:
        if self._closed:
            raise gym.error.ClosedEnvironmentError("This episode monitor is closed")
