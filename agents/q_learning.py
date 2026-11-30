import json
from pathlib import Path

import numpy as np

from .base_agent import LearningAgent, observation
from .config import ACTIONS, DEFAULT_Q, FEATURES, SEED, QConfig
from .files import atomic_output


class QLearningAgent(LearningAgent):
    def __init__(self, config=DEFAULT_Q, seed=SEED, training=True):
        super().__init__(config, seed, training)
        self.table = np.zeros((2**FEATURES, ACTIONS))

    @staticmethod
    def encode(state):
        key = 0
        for bit in observation(state):
            key = (key << 1) | int(bit)
        return key

    def greedy_action(self, state):
        return int(self.table[self.encode(state)].argmax())

    def learn(self, state, action, reward, next_state, done):
        if not self.training:
            return
        row = self.table[self.encode(state)]
        target = float(reward)
        if not done:
            target += self.config.gamma * self.table[self.encode(next_state)].max()
        row[action] += self.config.learning_rate * (target - row[action])
        self.updates += 1

    def save(self, path):
        with atomic_output(path) as temp:
            temp.write_text(json.dumps({**self._metadata(), "table": self.table.tolist()}))

    @classmethod
    def load(cls, path, *, training=False):
        data = json.loads(Path(path).read_text())
        agent = cls(QConfig(**data["config"]), training=training)
        agent._restore(data)
        agent.table[:] = data["table"]
        return agent
