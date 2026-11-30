import numpy as np

from .base_agent import BaseAgent
from .config import ACTIONS, SEED


class RandomAgent(BaseAgent):
    def __init__(self, seed=SEED):
        self.rng = np.random.default_rng(seed)

    def get_action(self, state):
        return int(self.rng.integers(ACTIONS))
