import numpy as np
import pytest
import torch

from agents import AStarAgent, QLearningAgent, RandomAgent, make_agent
from agents.astar_agent import successors
from agents.config import DQNConfig, QConfig
from agents.dqn_agent import DQNAgent
from environment import SnakeEnv, SnakeState
from models.replay_buffer import ReplayBuffer


@pytest.mark.parametrize("name", ["random", "astar", "qlearning", "dqn"])
def test_agent_runs_on_real_game(name):
    env = SnakeEnv(6, 5)
    env.reset(seed=14)
    agent = make_agent(name, seed=7)
    agent.reset()
    for _ in range(30):
        action = agent.get_action(env.state)
        assert type(action) is int and env.action_space.contains(action)
        _, _, terminated, truncated, _ = env.step(action)
        if terminated or truncated:
            break
    env.close()


def test_random_is_uniform_and_board_independent():
    a, b = RandomAgent(4), RandomAgent(4)
    actions = [a.get_action(None) for _ in range(9000)]
    assert actions == [b.get_action("other board") for _ in actions]
    assert all(abs(count - 3000) < 200 for count in np.bincount(actions))


@pytest.mark.parametrize(
    ("state", "length"),
    [
        (SnakeState(6, 4, ((2, 1), (1, 1), (0, 1)), (1, 0), (5, 1)), 3),
        # The food is behind the neck. The shortest legal route goes around it.
        (SnakeState(5, 4, ((2, 1), (1, 1), (0, 1)), (1, 0), (0, 2)), 3),
        # The body blocks the four-step Manhattan route until the tail moves.
        (
            SnakeState(
                4,
                3,
                ((2, 0), (1, 0), (1, 1), (1, 2), (2, 2), (3, 2), (3, 1), (3, 0)),
                (1, 0),
                (0, 2),
            ),
            6,
        ),
    ],
)
def test_astar_shortest_path_uses_legal_moves(state, length):
    agent = AStarAgent()
    path = agent.find_path(state)
    assert len(path) == length
    for cell in path:
        moves = dict(successors(state))
        state = moves[agent.get_action(state)]
        assert state.body[0] == cell
    assert state.body[0] == state.food


def test_astar_departing_tail_and_growth():
    state = SnakeState(4, 3, ((1, 1), (1, 2), (2, 2), (2, 1)), (0, -1), (3, 1))
    agent = AStarAgent()
    assert agent.find_path(state) == [(2, 1), (3, 1)]
    stepped = dict(successors(state))[agent.get_action(state)]
    assert len(stepped.body) == 4
    grown = dict(successors(stepped))[agent.get_action(stepped)]
    assert len(grown.body) == 5


def test_astar_no_path_and_budget_fallback():
    agent = AStarAgent()
    trapped = SnakeState(4, 3, ((0, 0), (1, 0), (1, 1), (0, 1), (0, 2)), (-1, 0), (3, 2))
    assert agent.find_path(trapped) == []
    assert not list(successors(trapped)) and agent.get_action(trapped) in (0, 1, 2)
    pocket = SnakeState(
        4,
        3,
        ((3, 1), (3, 0), (2, 0), (1, 0), (1, 1), (2, 1), (2, 2), (1, 2), (0, 2)),
        (0, 1),
        (0, 1),
    )
    assert agent.find_path(pocket) == []
    assert list(dict(successors(pocket))) == [agent.get_action(pocket)]
    state = SnakeState(6, 3, ((2, 0), (1, 0), (0, 0)), (1, 0), (5, 0))
    agent = AStarAgent(max_expansions=1)
    assert agent.find_path(state) == []
    assert agent.get_action(state) in dict(successors(state))
    agent.reset()
    assert not agent.path and not agent.recent


def test_q_bellman_terminal_and_evaluation(tmp_path):
    a = QLearningAgent(QConfig(learning_rate=0.5, gamma=0.8))
    state, other = np.zeros(7, dtype=int), np.ones(7, dtype=int)
    a.table[a.encode(other)] = [2, 4, 1]
    a.learn(state, 2, 1, other, False)
    assert a.table[0, 2] == pytest.approx(2.1)
    a.learn(state, 2, -1, other, True)
    assert a.table[0, 2] == pytest.approx(0.55)
    a.end_episode()
    a.save(tmp_path / "q.json")
    b = QLearningAgent.load(tmp_path / "q.json")
    assert b.get_action(state) == 2 and b.stats()["epsilon"] == 0
    b.learn(state, 2, -1, other, True)
    assert np.array_equal(a.table, b.table) and a.epsilon == b.epsilon


def test_replay_copies_inputs_wraps_and_samples_without_replacement():
    buffers = [ReplayBuffer(3, seed=9) for _ in range(2)]
    state = np.ones(7, dtype=np.int8)
    for buffer in buffers:
        for i in range(5):
            buffer.add(state, i % 3, i, 1 - state, i == 4)
    state[:] = 0
    first = buffers[0].sample(3)
    for left, right in zip(first, buffers[1].sample(3)):
        np.testing.assert_array_equal(left, right)
    assert len(buffers[0]) == 3 and set(first[2]) == {2, 3, 4}
    assert first[0].all() and not first[3].any()
    assert first[4].sum() == 1
    with pytest.raises(ValueError):
        buffers[0].sample(4)


def test_dqn_targets_gradient_and_sync(tmp_path):
    agent = DQNAgent(DQNConfig(hidden_size=8, batch_size=2, capacity=4, target_interval=2))
    state = np.ones(7, dtype=np.int8)
    features = torch.ones(2, 7)
    assert agent.online(features).shape == (2, 3)
    with torch.no_grad():
        for param in agent.target.parameters():
            param.zero_()
        agent.target[-1].bias.fill_(3)
    targets = agent.bellman_targets(
        torch.tensor([1.0, -1.0]), features, torch.tensor([False, True])
    )
    assert not targets.requires_grad
    torch.testing.assert_close(targets, torch.tensor([1 + 3 * agent.config.gamma, -1.0]))
    initial = [p.detach().clone() for p in agent.online.parameters()]
    agent.learn(state, 1, 1, state, False)
    assert agent.updates == 0
    assert np.isfinite(agent.learn(state, 1, 1, state, True))
    assert any(not torch.equal(a, b) for a, b in zip(initial, agent.online.parameters()))
    assert all(p.grad is None for p in agent.target.parameters())
    assert torch.eq(agent.target[-1].bias, 3).all()
    agent.learn(state, 2, 0, state, False)
    assert agent.updates == 2
    for a, b in zip(agent.online.parameters(), agent.target.parameters()):
        torch.testing.assert_close(a, b)
    agent.save(tmp_path / "dqn.pt")
    restored = DQNAgent.load(tmp_path / "dqn.pt", training=True)
    assert agent.learn(state, 0, -1, state, True) == restored.learn(state, 0, -1, state, True)
    for a, b in zip(agent.online.parameters(), restored.online.parameters()):
        torch.testing.assert_close(a, b, rtol=0, atol=0)
