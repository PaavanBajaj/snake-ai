import torch
from torch import nn

from models.network import QNetwork
from models.replay_buffer import ReplayBuffer

from .base_agent import LearningAgent, observation
from .config import DEFAULT_DQN, SEED, DQNConfig
from .files import atomic_output


def select_device(name):
    if name == "auto":
        if torch.cuda.is_available():
            return torch.device("cuda")
        name = "mps" if torch.backends.mps.is_available() else "cpu"
    return torch.device(name)


class DQNAgent(LearningAgent):
    def __init__(self, config=DEFAULT_DQN, seed=SEED, training=True, device="cpu"):
        super().__init__(config, seed, training)
        self.device = select_device(device)
        with torch.random.fork_rng(devices=[]):
            torch.default_generator.manual_seed(seed)
            self.online = QNetwork(config.hidden_size).to(self.device)
            self.target = QNetwork(config.hidden_size).to(self.device)
        self.target.load_state_dict(self.online.state_dict())
        self.target.requires_grad_(False).eval()
        self.online.train(training)
        self.optimizer = torch.optim.Adam(self.online.parameters(), lr=config.learning_rate)
        self.loss = nn.SmoothL1Loss()
        self.replay = ReplayBuffer(config.capacity, seed)

    def set_training(self, enabled):
        super().set_training(enabled)
        self.online.train(self.training)

    @torch.no_grad()
    def greedy_action(self, state):
        inputs = torch.as_tensor(observation(state), dtype=torch.float32, device=self.device)
        return int(self.online(inputs).argmax().item())

    @torch.no_grad()
    def bellman_targets(self, rewards, next_states, dones):
        future = self.target(next_states).amax(dim=1)
        return rewards + self.config.gamma * future.masked_fill(dones, 0.0)

    def learn(self, state, action, reward, next_state, done):
        if not self.training:
            return
        self.replay.add(observation(state), action, reward, observation(next_state), done)
        if len(self.replay) < self.config.batch_size:
            return
        batch = self.replay.sample(self.config.batch_size)
        states, actions, rewards, next_states, dones = (
            torch.as_tensor(array, device=self.device) for array in batch
        )
        estimates = self.online(states.float()).gather(1, actions[:, None]).squeeze(1)
        targets = self.bellman_targets(rewards, next_states.float(), dones)
        loss = self.loss(estimates, targets)
        self.optimizer.zero_grad(set_to_none=True)
        loss.backward()
        nn.utils.clip_grad_norm_(self.online.parameters(), self.config.gradient_clip)
        self.optimizer.step()
        self.updates += 1
        if self.updates % self.config.target_interval == 0:
            self.target.load_state_dict(self.online.state_dict())
        return loss.item()

    def save(self, path):
        replay = self.replay
        data = {
            **self._metadata(),
            "online": self.online.state_dict(),
            "target": self.target.state_dict(),
            "optimizer": self.optimizer.state_dict(),
            "replay_pos": replay.pos,
            "replay_rng": replay.rng.bit_generator.state,
            "replay": [torch.from_numpy(a[: len(replay)]) for a in replay.arrays()],
        }
        with atomic_output(path) as temp:
            torch.save(data, temp)

    @classmethod
    def load(cls, path, *, training=False, device="cpu"):
        data = torch.load(path, map_location="cpu", weights_only=True)
        agent = cls(DQNConfig(**data["config"]), training=training, device=device)
        agent._restore(data)
        agent.online.load_state_dict(data["online"])
        agent.target.load_state_dict(data["target"])
        agent.optimizer.load_state_dict(data["optimizer"])
        replay = agent.replay
        replay.size = len(data["replay"][0])
        replay.pos = data["replay_pos"]
        replay.rng.bit_generator.state = data["replay_rng"]
        for array, saved in zip(replay.arrays(), data["replay"]):
            array[: len(replay)] = saved.numpy()
        return agent
