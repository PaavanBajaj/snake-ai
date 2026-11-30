# Snake AI

`SnakeEnv` is a headless Gymnasium environment. Each call to `step` attempts one cell of movement. The optional Pygame viewer draws the snapshot produced by that call.

Play, train, or compare the four agents using the [club agent guide](agents/README.md).

## Run the club demo on a Mac

From the repository root, install the dependencies once with Python 3.10 or newer.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install '.[agents,test,viewer]'
```

Then double-click `Test SnakeAI.command` in Finder or run `"./Test SnakeAI.command"` from the repository root.

Choose **1** to play with the keyboard, **2–5** to watch an agent, **6** to benchmark all four, **7** to run the tests, or **8** for a short training run. A collision in keyboard play or a watched agent demo leaves the final board on screen. Press **Escape** to return to the menu. Demo scores and training logs are saved under `results/demo-runs/`.

**Contributors.** Paavan Bajaj developed the game environment, keyboard controls, viewer, and dashboard. Rudra Chopra developed the four agents, learning pipelines, trained checkpoints, benchmarks, and club launcher. [PaavanBajaj](https://github.com/PaavanBajaj) · [RudraChopra](https://github.com/RudraChopra)

## Watch Q-learning, DQN, and A* play

After the setup above, run a command from the repository root. The two learners each train for 100 episodes. The dashboard shows every move of episodes 10, 20, and so on, including exploratory turns. Use `--watch-every 1` to watch every episode.

**Train Q-learning**

```sh
.venv/bin/python -m training.train_q --episodes 100 --watch-every 10
```

**Train the deep Q-network (DQN)**

```sh
.venv/bin/python -m training.train_dqn --episodes 100 --watch-every 10
```

Each trainer saves its own checkpoint. To continue an existing run, add `--resume` and set `--episodes` to the new total.

**Watch A\* pathfinding**

A* plans a route from the current board. It has no training phase. This Mac launcher command shows game 20 after the first 19 run headlessly.

```sh
"./Test SnakeAI.command" 3
```

## View the Scoreboard layout

Open [the Scoreboard preview](visualization/index.html) from a downloaded checkout. The frame selector shows the nine approved keyboard and dashboard states. The preview opens offline in a browser. [Design measurements and selection](https://github.com/PaavanBajaj/snake-ai/issues/3#issuecomment-7265441832).

## Play with the keyboard

In a Python 3.10+ environment, install the viewer and launch the game from the repository root.

```sh
python -m pip install '.[viewer]'
python -m visualization.keyboard
```

The snake starts facing right and waits for a legal direction. Use the **arrow keys** or **WASD** to start and steer. Each tick accepts one turn and ignores direct reversals. **Space** pauses or resumes. After a collision, the impact mark and final move count stay on screen. **R** starts a fresh game, including after a loss in standalone play. **Esc** or the window close button exits. In the club menu, press **Esc** after a loss to return to the menu.

The default speed is 8 moves per second. Use `--speed` to choose a whole number from 1 to 30. For a slower game with repeatable apple placement, run `python -m visualization.keyboard --speed 2 --seed 15`.

## Attach the monitor to a training loop

From the repository root, install with Python 3.10 or newer.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

Run this example in the same shell. Set `csv_path` to a new filename in an existing directory. The monitor creates the file and raises `FileExistsError` if a run already exists there.

```sh
python - <<'PY'
import csv

from environment import SnakeEnv
from visualization import EpisodeMonitor

csv_path = "episodes.csv"
watch_every = None  # Headless logging. With the viewer installed, use 1 to watch all three.
with EpisodeMonitor(SnakeEnv(), csv_path=csv_path, watch_every=watch_every) as env:
    for seed in (15, 16, 17):
        observation, info = env.reset(seed=seed)  # Seeds apple placement.
        env.action_space.seed(seed)  # Only the example sampler needs this seed.
        while True:
            action = env.action_space.sample()  # Replace with your policy(observation).
            observation, reward, terminated, truncated, info = env.step(action)
            if terminated or truncated:
                break

with open(csv_path, newline="", encoding="utf-8") as output:
    for episode in csv.DictReader(output):
        print(episode)
PY
```

Keep the wrapper, reset, step, and end-flag check when you plug in your policy. Each completed episode writes one row. `episode` counts resets starting at 1, `apples` counts apples eaten, `moves` includes the fatal attempt, and `episode_return` sums all rewards. `end_reason` records a collision, win, no-food timeout, or a configured step limit. Resetting or closing partway through a game omits that episode from the CSV.

For a run without logging, use `with SnakeEnv() as env:` and the same reset and step loop. To replay a game, reset with its seed and board settings, then pass the recorded actions to `step` in order. The earlier `from snake_ai import SnakeEnv` import also works.

## Watch selected episodes and reopen the chart

After training, open either learner's score chart from the repository root.

```sh
.venv/bin/python -m visualization.plot checkpoints/qlearning/training.csv
.venv/bin/python -m visualization.plot checkpoints/dqn/training.csv
```

In the activated environment, run the sampled-action demo with a new CSV filename.

```sh
python -m pip install '.[viewer]'
python -m visualization.watch --episodes 100 --watch-every 50 --seed 14 --csv watched.csv
python -m visualization.plot watched.csv
```

The demo seeds the board and action sampler with 14 for episode 1, then increments the seed for each game. Episodes 50 and 100 open at eight frames per second, from reset through the final move. The intervening episodes run at full speed. Close the dashboard during episode 50 to detach it. The demo finishes all 100 games and prints the CSV path. The last command opens their score chart.

To watch your own loop, set `watch_every=50` in the wrapper above and pass the action your policy chose to `step`, including exploratory moves. The board, apples, and moves follow that call. The solid line plots apples for each completed episode at its recorded episode number. The dashed green line averages the most recent 20 completed scores, starting with the 20th completion. The CSV plot uses the same renderer and includes every completed headless game. [View the dashboard during episode 50](visualization/frames/dashboard-episode-50.png).

## Watch the seeded episode

In the activated environment, install the viewer and launch its desktop window from the repository root.

```sh
python -m pip install '.[viewer]'
python -m visualization.episode
```

Press **Space** to sample one move. With seed 15, the head starts at (5, 5) facing right, with the apple at (3, 9). The first two presses turn it up to (5, 4) and left to (4, 4). Move 16 eats the apple. Move 17 hits the bottom edge, leaving the final board visible until you close the window. [View the opening, first two turns, and final frame](visualization/frames/episode-seed-15.png).

To paint a board in your own Pygame loop, pass a surface reserved for it, the current snapshot, and the `info` from the same reset or step. In the 960 × 640 Scoreboard, the large board region is `(360, 40, 560, 560)` and the dashboard region is `(660, 223, 260, 260)`.

```python
from visualization.board import draw_board

observation, info = env.reset(seed=15)
board = screen.subsurface((360, 40, 560, 560))
draw_board(board, env.state, info)
pygame.display.flip()
```

Your loop chooses each action and calls `env.step(action)`. Pass the resulting snapshot and `info` to `draw_board`, including on the terminal step. Repainting a saved snapshot consumes no actions or random numbers.

## Agent interface

- `SnakeEnv(width=10, height=10)` starts a three-cell snake heading right. The minimum board is 4 columns by 2 rows.
- Actions are `0` straight, `1` right, and `2` left. The seven binary observation values are danger straight, right, left, then food ahead, right, behind, left. Diagonal food sets two bits.
- `env.state` is an immutable snapshot with `width`, `height`, head-first `body`, `heading` as a unit vector, and `food`. Coordinates start at the top left. Positive x points right and positive y points down. On an ordinary move, the head can enter the departing tail cell.
- Eating earns +1, collisions earn −1, and other moves earn 0. A collision or a full board sets `terminated`. On a full board, `food` is `None`.
- By default, four times the board area in consecutive moves without food sets `truncated`. Eating restarts the count. Pass a positive `max_moves_without_food` to change the limit or `None` to disable it for keyboard play.
- `info["moves"]` counts every attempted move, including a fatal one. `info["end_reason"]` is `None` during play and one of `"wall"`, `"body"`, `"win"`, `"no_food"`, or `"step_limit"` at the end. Use `reset(options={"max_steps": 1000})` to cap a single episode. Reaching the cap on a live board sets `truncated=True`. On collision, `info["attempted_cell"]` gives the target and `env.state` retains the last valid board.

## Verify the environment

Run Gymnasium's checker in the activated environment.

```sh
python -c 'from gymnasium.utils.env_checker import check_env; from environment import SnakeEnv; check_env(SnakeEnv(), skip_render_check=True)'
```
