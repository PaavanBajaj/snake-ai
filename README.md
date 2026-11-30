# Snake AI

`SnakeEnv` is a headless Gymnasium environment. Each call to `step` attempts one cell of movement. The game mechanics, board state, and rewards live in `environment/`.

## View the Scoreboard layout

Open [the Scoreboard preview](visualization/index.html) from a downloaded checkout. The frame selector shows the nine approved keyboard and dashboard states. The preview opens offline in a browser. [Design measurements and selection](https://github.com/PaavanBajaj/snake-ai/issues/3#issuecomment-7265441832).

## Run an episode

From the repository root, install with Python 3.10 or newer.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

Run this example in the same shell. The environment seed controls apple placement. The action space has its own seed for sampling moves.

```sh
python - <<'PY'
from environment import SnakeEnv

env = SnakeEnv()
observation, info = env.reset(seed=15)
env.action_space.seed(15)
while True:
    action = env.action_space.sample()  # Replace this line with your policy(observation).
    observation, reward, terminated, truncated, info = env.step(action)
    if terminated or truncated:
        print(f"{info['end_reason']} after {info['moves']} moves")
        break
env.close()
PY
```

To replay a game, reset with its seed and board settings, then pass the recorded actions to `step` in order. The earlier `from snake_ai import SnakeEnv` import also works.

## Agent interface

- `SnakeEnv(width=10, height=10)` starts a three-cell snake heading right. The minimum board is 4 columns by 2 rows.
- Actions are `0` straight, `1` right, and `2` left. The seven binary observation values are danger straight, right, left, then food ahead, right, behind, left. Diagonal food sets two bits.
- `env.state` is an immutable snapshot with `width`, `height`, head-first `body`, `heading` as a unit vector, and `food`. Coordinates start at the top left. Positive x points right and positive y points down. On an ordinary move, the head can enter the departing tail cell.
- Eating earns +1, collisions earn −1, and other moves earn 0. A collision or a full board sets `terminated`. On a full board, `food` is `None`.
- By default, four times the board area in consecutive moves without food sets `truncated`. Eating restarts the count. Pass a positive `max_moves_without_food` to change the limit or `None` to disable it for keyboard play.
- `info["moves"]` counts every attempted move, including a fatal one. `info["end_reason"]` is `None` during play and one of `"wall"`, `"body"`, `"win"`, or `"no_food"` at the end. On collision, `info["attempted_cell"]` gives the target and `env.state` retains the last valid board.

## Verify the environment

Run Gymnasium's checker in the activated environment.

```sh
python -c 'from gymnasium.utils.env_checker import check_env; from environment import SnakeEnv; check_env(SnakeEnv(), skip_render_check=True)'
```
