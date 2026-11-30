"""Defaults shared by training, evaluation and the four policies."""

from dataclasses import dataclass
from pathlib import Path

ACTIONS = 3
FEATURES = 7
SEED = 42
EPISODES = 2000
EVAL_EPISODES = 100
EVAL_SEED = 100_000
SAVE_EVERY = 50
AVERAGE_WINDOW = 50
CHECKPOINTS = Path("checkpoints")
RESULTS = Path("results")


@dataclass(frozen=True)
class GameConfig:
    width: int = 10
    height: int = 10
    max_steps: int = 1000

    def __post_init__(self):
        if self.width < 4 or self.height < 2 or self.max_steps < 1:
            raise ValueError("Use width >= 4, height >= 2 and a positive step limit")


@dataclass(frozen=True)
class QConfig:
    learning_rate: float = 0.15
    gamma: float = 0.95
    epsilon: float = 1.0
    epsilon_decay: float = 0.99
    epsilon_min: float = 0.03

    def __post_init__(self):
        if not 0 < self.learning_rate <= 1 or not 0 <= self.gamma <= 1:
            raise ValueError("Check learning_rate and gamma")
        if not 0 <= self.epsilon_min <= self.epsilon <= 1 or not 0 < self.epsilon_decay <= 1:
            raise ValueError("Check epsilon, epsilon_min and epsilon_decay")


@dataclass(frozen=True)
class DQNConfig(QConfig):
    learning_rate: float = 0.001
    hidden_size: int = 128
    capacity: int = 10_000
    batch_size: int = 64
    target_interval: int = 250
    gradient_clip: float = 10.0

    def __post_init__(self):
        super().__post_init__()
        if not 1 <= self.batch_size <= self.capacity or self.hidden_size < 1:
            raise ValueError("Check batch_size, capacity and hidden_size")
        if self.target_interval < 1 or self.gradient_clip <= 0:
            raise ValueError("Check target_interval and gradient_clip")


DEFAULT_Q = QConfig()
DEFAULT_DQN = DQNConfig()


def checkpoint_name(kind):
    return {"qlearning": "agent.json", "dqn": "agent.pt"}[kind]
