from dataclasses import FrozenInstanceError

import gymnasium as gym
import numpy as np
import pytest
from gymnasium.utils.env_checker import check_env
from numpy.typing import NDArray

from snake_ai import SnakeEnv


def test_gymnasium_contract() -> None:
    check_env(SnakeEnv(), skip_render_check=True)


def test_reset_starts_with_a_centered_snake_heading_right() -> None:
    env = SnakeEnv()
    # The first apple is down and left of the head, behind and right in this heading.
    observation, info = env.reset(seed=7)

    assert env.action_space == gym.spaces.Discrete(3)
    assert env.observation_space == gym.spaces.MultiBinary(7)
    assert env.observation_space.contains(observation)
    assert (env.state.width, env.state.height) == (10, 10)
    assert env.state.body == ((5, 5), (4, 5), (3, 5))
    assert env.state.heading == (1, 0)
    assert env.state.food is not None and env.state.food not in env.state.body
    assert observation.tolist() == [0, 0, 0, 0, 1, 1, 0]
    assert info["moves"] == 0


def test_wall_collision_counts_the_attempt_and_keeps_the_last_valid_body() -> None:
    # The apple is off the starting row. Two straight moves reach the right edge.
    env = SnakeEnv(width=6, height=4)
    env.reset(seed=7)
    for head_x in (4, 5):
        observation, reward, terminated, truncated, _ = env.step(0)
        assert env.observation_space.contains(observation)
        assert env.state.body[0] == (head_x, 2)
        assert (reward, terminated, truncated) == (0, False, False)

    at_wall = env.state
    observation, reward, terminated, truncated, info = env.step(0)
    assert env.observation_space.contains(observation)
    assert (reward, terminated, truncated) == (-1, True, False)
    assert (info["end_reason"], info["attempted_cell"], info["moves"]) == ("wall", (6, 2), 3)
    assert env.state.body == at_wall.body


def test_following_the_small_board_perimeter_grows_to_a_win() -> None:
    # From the bottom row, go around all eight cells, turning left at each corner.
    env = SnakeEnv(width=4, height=2)
    observation, _ = env.reset(seed=0)
    assert env.observation_space.contains(observation)
    lap = (0, 2, 2, 0, 0, 2, 2, 0)
    apples = 0
    for action in lap * 5:  # Each lap must visit the next apple.
        before = env.state
        assert before.food is not None and before.food not in before.body
        observation, reward, terminated, truncated, info = env.step(action)
        assert env.observation_space.contains(observation)
        assert not truncated
        ate = env.state.body[0] == before.food
        assert reward == int(ate)
        apples += int(ate)
        assert len(set(env.state.body)) == len(env.state.body) == 3 + apples
        assert terminated == (apples == 5)
        if terminated:
            assert (reward, info["end_reason"], env.state.food) == (1, "win", None)
            assert observation[3:].tolist() == [0, 0, 0, 0]
            break
    else:
        pytest.fail("The snake did not fill the board in five laps")


def test_an_apple_just_before_the_cutoff_restarts_the_allowance() -> None:
    # Eat on the second straight move, then turn away from the next apple.
    env = SnakeEnv(width=6, height=4, max_moves_without_food=3)
    env.reset(seed=5)
    for action, expected_reward in [(0, 0), (0, 1), (2, 0), (2, 0)]:
        _, reward, terminated, truncated, _ = env.step(action)
        assert (reward, terminated, truncated) == (expected_reward, False, False)
    _, reward, terminated, truncated, info = env.step(0)
    assert (reward, terminated, truncated) == (0, False, True)
    assert (info["end_reason"], info["moves"]) == ("no_food", 5)


def replay_small_board(actions: tuple[int, ...]) -> tuple[SnakeEnv, NDArray[np.int8]]:
    """Replay from the bottom row with the first apple one cell straight ahead."""
    env = SnakeEnv(4, 2)
    observation, _ = env.reset(seed=0)
    for action in actions:
        observation, _, terminated, truncated, _ = env.step(action)
        assert not (terminated or truncated)
    return env, observation


@pytest.mark.parametrize(
    ("actions", "heading", "food_bits"),
    [
        # In the bottom-right corner, the second apple is behind and left.
        ((0,), (1, 0), (0, 0, 1, 1)),
        # In the top-right corner, the apple is directly left.
        ((0, 2), (0, -1), (0, 0, 0, 1)),
        # After two left turns the next apple is straight ahead along the top row.
        ((0, 2, 2), (-1, 0), (1, 0, 0, 0)),
        # Turn into the departing tail. The apple is now behind and right.
        ((0, 2, 2, 0, 2), (0, 1), (0, 1, 1, 0)),
    ],
)
def test_relative_observation_predicts_each_possible_move(
    actions: tuple[int, ...], heading: tuple[int, int], food_bits: tuple[int, ...]
) -> None:
    for action in (0, 1, 2):
        env, observation = replay_small_board(actions)
        assert env.state.heading == heading
        assert tuple(observation[3:]) == food_bits
        after, reward, _, _, info = env.step(action)
        assert env.observation_space.contains(after)
        assert bool(observation[action]) == (reward == -1)
        assert bool(observation[action]) == (info["end_reason"] in ("wall", "body"))


def test_left_turn_can_enter_the_departing_tail() -> None:
    # Facing west above the tail, south is a legal left turn into (1, 1).
    env, observation = replay_small_board((0, 2, 2, 0))
    before = env.state
    assert before.body[-1] == (1, 1)
    assert observation[2] == 0
    _, reward, terminated, truncated, _ = env.step(2)
    assert (reward, terminated, truncated) == (0, False, False)
    assert env.state.body == ((1, 1), *before.body[:-1])


def test_seeded_replay_through_a_body_collision_preserves_snapshots() -> None:
    # Turn south one column earlier and a non-tail segment still occupies (2, 1).
    first, second = SnakeEnv(4, 2), SnakeEnv(4, 2)
    obs, info = first.reset(seed=0)
    other_obs, other_info = second.reset(seed=0)
    np.testing.assert_array_equal(obs, other_obs)
    assert (info, first.state) == (other_info, second.state)
    initial = first.state
    with pytest.raises(FrozenInstanceError):
        setattr(initial, "food", None)

    for action in (0, 2, 2, 2):
        previous = first.state
        result = first.step(action)
        replay = second.step(action)
        np.testing.assert_array_equal(result[0], replay[0])
        assert first.observation_space.contains(result[0])
        assert result[1:] == replay[1:]
        assert first.state == second.state

    _, reward, terminated, truncated, info = result
    assert (reward, terminated, truncated) == (-1, True, False)
    assert (info["end_reason"], info["attempted_cell"], info["moves"]) == ("body", (2, 1), 4)
    assert (2, 1) in previous.body[:-1]
    assert first.state == previous
    assert initial.body == ((2, 1), (1, 1), (0, 1))
    assert initial.food == (3, 1)


@pytest.mark.parametrize(
    ("env", "cutoff"),
    [
        (SnakeEnv(6, 4), 96),
        (SnakeEnv(6, 4, max_moves_without_food=3), 3),
        (SnakeEnv(6, 4, max_moves_without_food=None), None),
    ],
    ids=["four-times-area", "three-moves", "disabled"],
)
def test_no_food_cutoff_on_a_safe_loop(env: SnakeEnv, cutoff: int | None) -> None:
    # Four right turns make a square in the middle, away from the apple at (4, 3).
    env.reset(seed=7)
    for move in range(1, (cutoff or 100) + 1):
        observation, reward, terminated, truncated, info = env.step(1)
        assert env.observation_space.contains(observation)
        assert (reward, terminated, truncated) == (0, False, move == cutoff)
        assert info["end_reason"] == ("no_food" if truncated else None)


def test_reset_starts_a_fresh_episode_after_truncation() -> None:
    # One safe, foodless turn exhausts this limit on each replay.
    env = SnakeEnv(6, 4, max_moves_without_food=1)
    for _ in range(2):
        with pytest.raises(gym.error.ResetNeeded):
            env.step(1)
        _, info = env.reset(seed=7)
        assert info["moves"] == 0
        _, reward, terminated, truncated, info = env.step(1)
        assert (reward, terminated, truncated, info["moves"]) == (0, False, True, 1)


def test_rejects_boards_too_small_for_the_start_and_nonpositive_limits() -> None:
    for width, height in ((3, 2), (4, 1)):
        with pytest.raises(ValueError):
            SnakeEnv(width, height)
    with pytest.raises(ValueError):
        SnakeEnv(max_moves_without_food=0)
