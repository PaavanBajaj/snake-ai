"""Agent factory used by the launcher and dashboard."""

from .astar_agent import AStarAgent
from .config import SEED
from .q_learning import QLearningAgent
from .random_agent import RandomAgent


def make_agent(name, *, seed=SEED, checkpoint=None, training=False, device="cpu", config=None):
    if name in ("qlearning", "dqn"):
        agent_type = QLearningAgent
        options = {"training": training}
        if name == "dqn":
            from .dqn_agent import DQNAgent

            agent_type = DQNAgent
            options["device"] = device
        if checkpoint is not None:
            return agent_type.load(checkpoint, **options)
        if config is not None:
            options["config"] = config
        return agent_type(seed=seed, **options)
    if checkpoint is not None:
        raise ValueError(f"{name} does not use a checkpoint")
    if name == "random":
        return RandomAgent(seed)
    if name == "astar":
        return AStarAgent()
    raise ValueError(f"Unknown agent: {name}")
