# Snake agents

Run these commands from the repository root in a Python 3.10+ virtual environment. The four policies work headlessly. The viewer extra supplies Pygame for the existing rendering tests.

```sh
python -m pip install '.[agents,test,viewer]'
python -m pytest -q
python main.py --agent random
python main.py --agent astar
python main.py --agent qlearning
python main.py --agent dqn
python main.py --benchmark --episodes 100 --json
```

## Use a policy in the viewer or episode monitor

```python
from agents import make_agent
from environment import SnakeEnv

agent = make_agent("dqn", checkpoint="checkpoints/club/dqn/agent.pt")
with SnakeEnv() as env:
    observation, info = env.reset(seed=15)
    agent.reset()
    while True:
        action = agent.get_action(env.unwrapped.state)
        observation, reward, terminated, truncated, info = env.step(action)
        # The viewer can draw env.unwrapped.state and info here, including the last move.
        if terminated or truncated:
            break

print(agent.stats())
```

Use `make_agent("random", seed=15)`, `make_agent("astar")`, or `make_agent("qlearning", checkpoint="checkpoints/club/qlearning/agent.json")` with the same loop. Replace `SnakeEnv()` with `EpisodeMonitor(SnakeEnv(), csv_path=...)` to record a completed game through the existing logger. A graphical loop can call `get_action` once per game tick and repaint the same snapshot between ticks.

All four policies accept `env.unwrapped.state` and return a Python integer. Straight is 0, right is 1, and left is 2. Random draws uniformly from all three. A* uses the full board to search for food. Its heap orders states by moves so far plus Manhattan distance. Each successor advances the body and retains the tail on growth. A cached path is reused while the snapshot matches its predicted state. If the food is unreachable or search reaches 600 expansions, the agent picks a legal move with the largest reachable area and breaks ties by recent visits and distance. If every move collides, it returns straight.

The learners also accept the seven-bit observation from `reset` or `step`. Three bits flag danger straight, right, and left. Four describe food ahead, right, behind, and left relative to the current heading. The Q table packs these bits into an integer from 0 to 127 and stores three action values per row. DQN maps the same seven inputs through two 128-unit ReLU layers to three action values. It samples from a 10,000-transition replay buffer, minimizes Smooth L1 loss with Adam, clips gradient norms at 10, and copies the online network into the target network every 250 optimizer updates.

## Train or resume

```sh
python -m training.train_q --episodes 2000
python -m training.train_dqn --episodes 2000
python -m training.train_dqn --resume --episodes 2500
```

Add `--watch-every 50` to either trainer to watch every move of every 50th training episode, including exploratory turns. Use `1` to watch every episode. The other episodes run headlessly. Resumed runs keep the episode numbering and score history. Training time for watched runs includes time spent displaying frames.

Open a training run's apple chart with `python -m visualization.plot checkpoints/dqn/training.csv`. To chart one policy from the shared benchmark, use `python -m visualization.plot results/club/episodes.csv --agent dqn`.

The default run directories are `checkpoints/qlearning` and `checkpoints/dqn`. To keep multiple runs, supply a different `--run-dir` for each. Resume uses the saved board, seed, hyperparameters, exploration state and, for DQN, replay memory, target network and optimizer. The episode count is the total to reach. Each completed episode uses the base seed plus its zero-based index. Ctrl-C finishes the current episode and saves a consistent checkpoint. The checkpoint and `training.csv` are written every 50 episodes and on exit. The CSV records apples, reward, attempted moves, end reason, best score, trailing 50-episode mean, epsilon used, and accumulated training seconds.

Both learners receive the game's +1 for an apple, −1 for collision, and 0 for other moves. A win or collision ends the Bellman target at the immediate reward. The built-in no-food timeout and the runner's step cap truncate a live state, so its target includes the discounted future value. Exploration decays once per completed training episode. `make_agent` and checkpoint loading default to greedy evaluation. Use `training=True` to learn, or `agent.set_training(False)` to switch an existing learner to evaluation. `agent.stats()` returns the effective epsilon, update count, mode, logged episode count and training time. Baselines return an empty stats dictionary.

Defaults live in [config.py](config.py). Use either trainer's `--help` for overrides including `--seed`, `--max-steps`, `--learning-rate`, `--gamma`, and `--save-every`. DQN also exposes batch size, replay capacity, target interval, and device. CPU is the default. Select `--device mps` on a supported Mac, `--device cuda` on a CUDA machine, or `--device auto` for detection.

## Benchmarks and dashboard data

```sh
python -m evaluation.benchmark --episodes 100 --seed 100000 --json
```

The launcher and benchmark first look for a local training checkpoint, then for the shipped club checkpoint. If neither exists, the row identifies the learner as untrained. Set `--q-checkpoint` and `--dqn-checkpoint` to choose exact files, or `--untrained` for fresh learners. All agents share board settings, no-food rules, step cap, and evaluation seeds. Each seed gives the same initial board. Later apples depend on which cells each policy leaves empty.

Read `results/benchmark/episodes.csv` for one row per agent and seed. For the viewer, `score` corresponds to apples, `steps` to attempted moves, and `total_reward` to episode return. `end_reason` comes from the game or is `step_limit` for the runner's cap. `summary.csv` includes mean, median, maximum and population standard deviation of scores. `mean_steps` measures survival in game moves. `mean_survival_seconds` measures elapsed headless play per episode. `mean_decision_us` is total action-selection time divided by the number of moves. `evaluation_seconds` covers each agent's complete episode loop, including resets. Training time covers training episodes and excludes checkpoint I/O. Blank training times indicate unavailable or inapplicable measurements. Use `--output DIR` to choose the destination and `--json` for a JSON summary.

### Club sample

Both shipped models trained on CPU for 800 episodes with seeds 42–841 and default hyperparameters. On the 10 × 10 board, each agent then played 100 episodes with seeds 100000–100099, a 1,000-step cap and the game's 400-move no-food limit.

| Agent | Mean apples | Median | Highest |
| --- | ---: | ---: | ---: |
| Random | 0.14 | 0 | 2 |
| A* | 32.32 | 32.5 | 63 |
| Q-learning | 17.50 | 18 | 33 |
| DQN | 18.58 | 18 | 37 |

A* saw the full board. Both learners acted greedily from seven features. These results describe one training seed and the listed evaluation boards. The [episode records](../results/club/episodes.csv), [full metrics](../results/club/summary.csv), and [trained checkpoints and training logs](../checkpoints/club/) are in the checkout. To repeat the comparison after local training, pass the two explicit club checkpoint paths.

The agent suite uses hand-built snapshots for pathfinding edge cases and fixed arrays for numerical checks. Training, checkpoint continuation, benchmark, and monitor integration tests step the real game. Run `python -m pytest -q agent_tests` for the headless suite.
