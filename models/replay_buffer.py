import numpy as np

from agents.config import ACTIONS, FEATURES


class ReplayBuffer:
    """Fixed-size ring of seven-bit observations in insertion slots."""

    def __init__(self, capacity, seed=None):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.rng = np.random.default_rng(seed)
        self.states = np.empty((capacity, FEATURES), dtype=np.int8)
        self.next_states = np.empty_like(self.states)
        self.actions = np.empty(capacity, dtype=np.int64)
        self.rewards = np.empty(capacity, dtype=np.float32)
        self.dones = np.empty(capacity, dtype=bool)
        self.size = 0
        self.pos = 0

    def __len__(self):
        return self.size

    def arrays(self):
        return self.states, self.actions, self.rewards, self.next_states, self.dones

    def add(self, state, action, reward, next_state, done):
        if action not in range(ACTIONS):
            raise ValueError("Invalid Snake action")
        i = self.pos
        self.states[i] = state
        self.actions[i] = action
        self.rewards[i] = reward
        self.next_states[i] = next_state
        self.dones[i] = done
        self.pos = (i + 1) % self.capacity
        self.size = min(self.size + 1, self.capacity)

    def sample(self, batch_size):
        if not 0 < batch_size <= self.size:
            raise ValueError("Batch size must be between one and the buffer size")
        indices = self.rng.choice(self.size, batch_size, replace=False)
        return tuple(array[indices] for array in self.arrays())
