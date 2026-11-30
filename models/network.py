from torch import nn

from agents.config import ACTIONS, DEFAULT_DQN, FEATURES


class QNetwork(nn.Sequential):
    def __init__(self, hidden_size=DEFAULT_DQN.hidden_size):
        super().__init__(
            nn.Linear(FEATURES, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, ACTIONS),
        )
