"""Preserve the environment imports used by earlier snake-ai installations."""

from environment.snake import SnakeEnv
from environment.state import Body, Cell, Observation, SnakeState

__all__ = ["SnakeEnv", "SnakeState", "Body", "Cell", "Observation"]
