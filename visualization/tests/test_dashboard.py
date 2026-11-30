"""Exercise the watched monitor, its Pygame frames, and the saved score chart."""

import sys
from pathlib import Path

import numpy as np
import pygame
import pytest

from environment import SnakeEnv
from visualization import EpisodeMonitor
from visualization.board import draw_board
from visualization.history import ScoreHistory
from visualization.plot import render_chart


@pytest.mark.parametrize("completed", [0, 1, 19, 20, 21])
def test_saved_scores_and_full_window_means(tmp_path: Path, completed: int) -> None:
    path = tmp_path / "episodes.csv"
    apples = ([0] * 19 + [4, 6])[:completed]
    path.write_text(
        "episode,apples,moves,episode_return,end_reason\n"
        + "".join(f"{i},{score},30,{score - 1},wall\n" for i, score in enumerate(apples, 1))
    )
    history = ScoreHistory.from_csv(path)
    assert history.scores == list(enumerate(apples, 1))
    # The second window drops a zero and includes both 4 and 6.
    assert history.means == [(20, 0.2), (21, 0.5)][:max(0, completed - 19)]


def test_score_and_mean_appear_at_their_first_completion() -> None:
    def ink(surface: pygame.Surface, color: str) -> int:
        # Restrict the probe to the data area so the always-visible key cannot pass it.
        plot = surface.subsurface((66, 183, 537, 307))
        return pygame.mask.from_threshold(plot, pygame.Color(color), (1, 1, 1, 255)).count()

    history = ScoreHistory()
    empty = render_chart(history)
    score, mean = "#AAB49E", "#C6FC58"
    assert (ink(empty, score), ink(empty, mean)) == (0, 0)
    assert empty.get_at((45, 139)) == pygame.Color(score)
    assert empty.get_at((154, 139)) == pygame.Color(mean)
    assert empty.get_at((161, 139)) == pygame.Color("black")  # Dashed key.
    history.add(1, 0)
    one = render_chart(history)
    assert ink(one, score) > 0 and ink(one, mean) == 0
    for episode in range(2, 20):
        history.add(episode, 0)
    assert ink(render_chart(history), mean) == 0
    history.add(20, 4)
    first_mean = ink(render_chart(history), mean)
    assert first_mean > 0
    history.add(21, 6)
    assert ink(render_chart(history), mean) > first_mean


@pytest.mark.parametrize(("every", "episodes"), [(2, 6), (1, 6), (50, 51)])
def test_watching_the_callers_actual_steps(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, every: int, episodes: int,
) -> None:
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    delays: list[int] = []
    monkeypatch.setattr(pygame.time, "wait", delays.append)
    presented = 0
    flip = pygame.display.flip

    def count_presentations() -> None:
        nonlocal presented
        flip()
        presented += 1

    monkeypatch.setattr(pygame.display, "flip", count_presentations)
    csv_path, log_path = tmp_path / "watched.csv", tmp_path / "headless.csv"
    # Shorten only the 51-episode run. The six-game samples include eating and collisions.
    cutoff = 2 if every == 50 else 400
    bare, logged_game, watched_game = (SnakeEnv(max_moves_without_food=cutoff) for _ in range(3))
    board = pygame.Surface((260, 260))

    with bare, EpisodeMonitor(logged_game, log_path) as log, EpisodeMonitor(
        watched_game, csv_path, watch_every=every
    ) as watch:
        for episode in range(1, episodes + 1):
            visible = episode % every == 0
            seed = 14 + episode
            bare.action_space.seed(seed)
            previous_frames = presented
            observation, info = bare.reset(seed=seed)
            for monitor in (log, watch):
                replay, replay_info = monitor.reset(seed=seed)
                np.testing.assert_array_equal(replay, observation)
                assert replay_info == info

            while True:
                assert bare.state == logged_game.state == watched_game.state
                assert presented == previous_frames + int(visible)
                assert len(delays) == presented
                if visible:
                    screen = pygame.display.get_surface()
                    draw_board(board, bare.state, info)
                    actual = screen.subsurface((660, 223, 260, 260))
                    assert pygame.image.tobytes(actual, "RGB") == pygame.image.tobytes(board, "RGB")
                    if not info["moves"] or info["end_reason"]:
                        # The reset of episode 4 must already show all three completed games.
                        saved = ScoreHistory.from_csv(log_path)
                        assert len(saved.scores) == episode - int(info["end_reason"] is None)
                        region = (0, 110, 640, 530)
                        live = screen.subsurface(region)
                        after_exit = render_chart(saved).subsurface(region)
                        assert pygame.image.tobytes(live, "RGB") == pygame.image.tobytes(after_exit, "RGB")
                if info["end_reason"]:
                    break
                previous_frames = presented
                action = bare.action_space.sample()
                result = bare.step(action)
                info = result[4]
                for monitor in (log, watch):
                    observed = monitor.step(action)
                    np.testing.assert_array_equal(observed[0], result[0])
                    assert observed[1:] == result[1:]

    assert csv_path.read_bytes() == log_path.read_bytes()
    assert len(ScoreHistory.from_csv(csv_path).scores) == episodes
    assert all(ms > 0 for ms in delays)


def test_abandoned_reset_leaves_a_gap_in_the_mean(tmp_path: Path) -> None:
    path = tmp_path / "gap.csv"
    with EpisodeMonitor(SnakeEnv(4, 2), path) as env:
        for episode in range(1, 22):
            env.reset(seed=0)
            env.step(0)
            if episode != 2:
                env.step(0)  # Finish 20 games, each with one apple.
    history = ScoreHistory.from_csv(path)
    assert history.scores[:2] == [(1, 1), (3, 1)]
    assert history.means == [(21, 1.0)]


@pytest.mark.parametrize(("actions", "reason"), [((0, 0), "wall"), ((0, 2, 2, 2), "body")])
def test_watched_collision_waits_for_escape(tmp_path, monkeypatch, actions, reason):
    from pygame import freetype
    from visualization.scoreboard import DISPLAY_FACES

    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setattr(pygame.time, "wait", lambda ms: None)
    path = tmp_path / "loss.csv"
    events = iter([
        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE),
        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r),
        pygame.event.Event(pygame.WINDOWEXPOSED),
        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE),
    ])
    frames = []

    def wait():
        screen = pygame.display.get_surface()
        header = pygame.Surface((280, 100))
        font = freetype.SysFont(DISPLAY_FACES, 41, bold=True)
        font.render_to(header, (10, 18), "You've lost", "white", size=37)
        font.render_to(header, (10, 68), "Press Escape to return", "white", size=18)
        assert pygame.image.tobytes(screen.subsurface((650, 0, 280, 100)), "RGB") == pygame.image.tobytes(header, "RGB")
        assert len(path.read_text().splitlines()) == 2
        frames.append(pygame.image.tobytes(screen, "RGB"))
        return next(events)

    monkeypatch.setattr(pygame.event, "wait", wait)
    with EpisodeMonitor(SnakeEnv(4, 2), path, watch_every=1, hold_on_loss=True) as monitor:
        monitor.reset(seed=0)
        for action in actions:
            _, _, terminated, _, info = monitor.step(action)
        assert terminated and info["end_reason"] == reason
        assert len(frames) == 4 and len(set(frames)) == 1
        assert not pygame.display.get_init()


def test_hold_skips_a_headless_loss_and_a_watched_win(tmp_path, monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setattr(pygame.time, "wait", lambda ms: None)
    monkeypatch.setattr(pygame.event, "wait", lambda: pytest.fail("Unexpected loss screen"))
    with EpisodeMonitor(SnakeEnv(4, 2), tmp_path / "win.csv", watch_every=2, hold_on_loss=True) as monitor:
        for actions, reason in [((0, 0), "wall"), ((0, 2, 2, 0, 0, 2), "win")]:
            monitor.reset(seed=0)
            for action in actions:
                _, _, terminated, _, info = monitor.step(action)
            assert terminated and info["end_reason"] == reason


def test_mean_remains_visible_when_episodes_share_a_pixel() -> None:
    history = ScoreHistory()
    # After many abandoned resets the two full windows map to the same plotted pixel.
    for episode in range(5001, 5022):
        history.add(episode, 0)
    chart = render_chart(history)
    assert chart.get_at((596, 483)) == pygame.Color("#C6FC58")


@pytest.mark.parametrize("close_at_terminal", [False, True])
def test_window_close_detaches_for_the_rest_of_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, close_at_terminal: bool,
) -> None:
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setattr(pygame.time, "wait", lambda ms: None)
    path = tmp_path / "episodes.csv"
    with EpisodeMonitor(SnakeEnv(4, 2), path, watch_every=2) as env:
        for episode in range(1, 7):
            env.reset(seed=0)
            if episode >= 3:
                assert not pygame.display.get_init()
            env.step(0)  # Eat the apple directly ahead.
            if episode == 2 and not close_at_terminal:
                pygame.event.post(pygame.event.Event(pygame.QUIT))
            _, reward, terminated, truncated, info = env.step(0)
            assert (reward, terminated, truncated, info["end_reason"]) == (-1, True, False, "wall")
            if episode == 2 and close_at_terminal:
                # A click during the last frame's dwell must survive the next unwatched reset.
                pygame.event.post(pygame.event.Event(pygame.WINDOWCLOSE))
            elif episode >= 2:
                assert not pygame.display.get_init()
    assert path.read_text().splitlines()[1:] == [f"{i},1,2,0,wall" for i in range(1, 7)]


def test_demo_csv_opens_as_the_same_chart(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from visualization import plot, watch

    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setattr(pygame.time, "wait", lambda ms: None)
    path = tmp_path / "sample.csv"
    monkeypatch.setattr(sys, "argv", ["watch", "--episodes", "3", "--watch-every", "2",
                                    "--seed", "15", "--csv", str(path)])
    watch.main()
    assert path.read_text().splitlines()[1:] == [
        "1,1,17,0,wall", "2,0,13,-1,wall", "3,0,32,-1,wall"
    ]
    expected = render_chart(ScoreHistory.from_csv(path))
    flip = pygame.display.flip
    frames = []

    def close_after_opening() -> None:
        flip()
        frames.append(pygame.image.tobytes(pygame.display.get_surface(), "RGB"))
        pygame.event.post(pygame.event.Event(pygame.QUIT))

    monkeypatch.setattr(pygame.display, "flip", close_after_opening)
    monkeypatch.setattr(sys, "argv", ["plot", str(path)])
    plot.main()
    assert frames and all(frame == pygame.image.tobytes(expected, "RGB") for frame in frames)
    assert not pygame.display.get_init()
