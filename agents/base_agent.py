from abc import ABC, abstractmethod
from dataclasses import asdict

import numpy as np

from environment import SnakeState

from .config import ACTIONS, FEATURES


def observation(state):
    if isinstance(state, SnakeState):
        return state.observation()
    values = np.asarray(state)
    if values.shape != (FEATURES,) or not np.all((values == 0) | (values == 1)):
        raise ValueError(f"Expected {FEATURES} binary features from SnakeEnv")
    return values


class BaseAgent(ABC):
    @abstractmethod
    def get_action(self, state) -> int:
        """Choose straight (0), right (1) or left (2)."""

    def reset(self):
        """Start a new episode. Learned parameters and RNG streams carry over."""

    def stats(self):
        return {}


class LearningAgent(BaseAgent):
    def __init__(self, config, seed, training):
        self.config = config
        self.rng = np.random.default_rng(seed)
        self.epsilon = config.epsilon
        self.training = training
        self.updates = 0
        self.run = {}

    def get_action(self, state):
        if self.training and self.rng.random() < self.epsilon:
            return int(self.rng.integers(ACTIONS))
        return self.greedy_action(state)

    @abstractmethod
    def greedy_action(self, state):
        """Choose the action with the highest estimated return."""

    def set_training(self, enabled):
        self.training = bool(enabled)

    def end_episode(self):
        if self.training:
            self.epsilon = max(self.config.epsilon_min, self.epsilon * self.config.epsilon_decay)

    def stats(self):
        return {
            "updates": self.updates,
            "epsilon": self.epsilon if self.training else 0.0,
            "training": self.training,
            "episodes": len(self.run.get("history", [])),
            "training_seconds": self.run.get("training_seconds"),
        }

    def _metadata(self):
        return {
            "version": 1,
            "kind": type(self).__name__,
            "config": asdict(self.config),
            "epsilon": self.epsilon,
            "updates": self.updates,
            "rng": self.rng.bit_generator.state,
            "run": self.run,
        }

    def _restore(self, data):
        if data["version"] != 1 or data["kind"] != type(self).__name__:
            raise ValueError("Incompatible Snake agent checkpoint")
        self.epsilon = data["epsilon"]
        self.updates = data["updates"]
        self.rng.bit_generator.state = data["rng"]
        self.run = data["run"]
