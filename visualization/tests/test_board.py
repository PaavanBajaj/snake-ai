"""Pixel and replay checks through a real SDL display and the public SnakeEnv API."""

from collections.abc import Iterator

import numpy as np
import pygame
import pytest

from environment import SnakeEnv
from visualization.board import draw_board


def color_mask(surface: pygame.Surface, color: str) -> pygame.mask.Mask:
    return pygame.mask.from_threshold(surface, pygame.Color(color), (1, 1, 1, 255))


@pytest.fixture
def screen(monkeypatch: pytest.MonkeyPatch) -> Iterator[pygame.Surface]:
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    pygame.display.init()
    try:
        yield pygame.display.set_mode((960, 640))
    finally:
        pygame.display.quit()


@pytest.mark.parametrize(
    ("size", "region", "origin", "cell"),
    [
        ((10, 10), (360, 40, 560, 560), (360, 40), 56),
        ((4, 2), (360, 40, 560, 560), (528, 264), 56),
        ((4, 16), (360, 40, 560, 560), (570, 40), 35),
        ((10, 10), (660, 223, 260, 260), (660, 223), 26),
    ],
)
def test_board_fits_the_selected_region(
    screen: pygame.Surface, size: tuple[int, int], region: tuple[int, int, int, int],
    origin: tuple[int, int], cell: int,
) -> None:
    env = SnakeEnv(*size)
    _, info = env.reset(seed=15)
    # The dashboard owns everything outside its board, including the history plot.
    screen.fill("purple")
    draw_board(screen.subsurface(region), env.state, info)
    pygame.display.flip()
    assert screen.get_at((region[0] - 1, region[1])) == pygame.Color("purple")

    x, y = origin
    assert screen.get_at((x, y)) == pygame.Color("#66705e")
    bottom_right = x + size[0] * cell - 1, y + size[1] * cell - 1
    assert screen.get_at(bottom_right) == pygame.Color("#66705e")
    for i, (col, row) in enumerate(env.state.body):
        center = x + col * cell + cell // 2, y + row * cell + cell // 2
        assert screen.get_at(center) == pygame.Color("white" if i == 0 else "#dde4d2")
    assert env.state.food is not None
    col, row = env.state.food
    food = screen.subsurface((x + col * cell, y + row * cell, cell, cell))
    assert food.get_at((cell // 2, cell // 2)) == pygame.Color("black")
    assert color_mask(food, "#c6fc58").count() > 0


def test_a_board_taller_than_the_region_still_fits(screen: pygame.Surface) -> None:
    # SnakeEnv also accepts boards with more rows than the dashboard has pixels.
    region = screen.subsurface((660, 223, 260, 260))
    env = SnakeEnv(20, 520)
    _, info = env.reset(seed=15)
    draw_board(region, env.state, info)
    assert region.get_at((130, 130)) == pygame.Color("white")
    assert color_mask(region, "#c6fc58").count() > 0


@pytest.mark.parametrize(
    ("actions", "attempt", "edge_pixel"),
    [
        ((0, 0), (4, 1), (751, 348)),
        ((1,), (2, 2), (668, 375)),
        ((2, 0), (2, -1), (668, 264)),
        ((2, 2, 0, 0), (-1, 0), (528, 292)),
    ],
)
def test_wall_bracket_marks_the_struck_edge(
    screen: pygame.Surface, actions: tuple[int, ...], attempt: tuple[int, int],
    edge_pixel: tuple[int, int],
) -> None:
    env = SnakeEnv(4, 2)
    env.reset(seed=0)
    for action in actions:
        last_valid = env.state
        _, _, _, _, info = env.step(action)
    assert (info["end_reason"], info["attempted_cell"]) == ("wall", attempt)
    assert env.state == last_valid
    draw_board(screen.subsurface((360, 40, 560, 560)), env.state, info)
    assert screen.get_at(edge_pixel) == pygame.Color("#ff936d")
    x, y = last_valid.body[0]
    head = pygame.Rect(528 + x * 56, 264 + y * 56, 56, 56)
    assert screen.get_at(head.center) == pygame.Color("white")
    bracket = color_mask(screen.subsurface(head), "#ff936d")
    assert bracket.count() == color_mask(screen, "#ff936d").count()


def test_body_impact_and_full_board_win(screen: pygame.Surface) -> None:
    board = screen.subsurface((360, 40, 560, 560))
    env = SnakeEnv(4, 2)
    env.reset(seed=0)
    # Eat twice, then turn south into the occupied (2, 1).
    for action in (0, 2, 2, 2):
        _, _, _, _, info = env.step(action)
    assert (info["end_reason"], info["attempted_cell"]) == ("body", (2, 1))
    draw_board(board, env.state, info)
    cross = color_mask(screen, "#ff936d")
    assert cross.get_at((668, 348))
    assert cross.get_at((678, 358)) and cross.get_at((658, 358))
    assert color_mask(screen.subsurface((640, 320, 56, 56)), "#ff936d").count() == cross.count()

    # Reuse the same display. Winning must erase both the previous cross and the apple.
    env.reset(seed=0)
    for action in (0, 2, 2, 0, 0, 2):
        _, _, _, _, info = env.step(action)
        draw_board(board, env.state, info)
    assert info["end_reason"] == "win"
    assert color_mask(board, "#c6fc58").count() == color_mask(board, "#ff936d").count() == 0
    for row in range(2):
        for col in range(4):
            expected = "white" if (col, row) == (0, 1) else "#dde4d2"
            assert screen.get_at((556 + 56 * col, 292 + 56 * row)) == pygame.Color(expected)


def test_redrawing_preserves_the_callers_replay(screen: pygame.Surface) -> None:
    visible, headless = SnakeEnv(), SnakeEnv()
    obs, info = visible.reset(seed=15)
    other_obs, other_info = headless.reset(seed=15)
    visible.action_space.seed(15)
    headless.action_space.seed(15)
    board = screen.subsurface((360, 40, 560, 560))
    saved = []
    for move in range(18):
        saved.append((visible.state, headless.state))
        for _ in range(3):
            draw_board(board, visible.state, info)
            pygame.display.flip()
            pygame.event.pump()
        np.testing.assert_array_equal(obs, other_obs)
        assert (info, visible.state) == (other_info, headless.state)
        if move == 17:
            break
        action = visible.action_space.sample()
        assert action == headless.action_space.sample()
        obs, reward, terminated, truncated, info = visible.step(action)
        other_obs, *outcome, other_info = headless.step(action)
        assert [reward, terminated, truncated] == outcome
    # This trace includes an apple respawn and a fatal turn into the bottom wall.
    assert all(snapshot == replay for snapshot, replay in saved)
    assert saved[0][0].food == (3, 9) and visible.state.food == (6, 6)
    assert (info["end_reason"], info["attempted_cell"]) == ("wall", (3, 10))


def test_desktop_example_shows_each_move_and_holds_the_last_frame(
    screen: pygame.Surface, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from visualization.episode import main

    # Capture pixels as they reach SDL. Queue real display and key events in order.
    frames: list[pygame.Surface] = []
    flip = pygame.display.flip

    def capture() -> None:
        flip()
        frames.append(pygame.display.get_surface().copy())

    monkeypatch.setattr(pygame.display, "flip", capture)
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.WINDOWEXPOSED))
    for _ in range(18):  # The last Space arrives after the fatal seventeenth move.
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    pygame.event.post(pygame.event.Event(pygame.WINDOWEXPOSED))
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    main()
    assert not pygame.display.get_init()
    assert len(frames) == 20
    assert pygame.image.tobytes(frames[0], "RGB") == pygame.image.tobytes(frames[1], "RGB")
    # The reset points east, the first turn north, and the second west. Probe the
    # tip and the two cutout eyes of each head at its expected screen position.
    for frame, tip, eye1, eye2 in [
        (frames[0], (687, 348), (668, 337), (668, 359)),
        (frames[2], (668, 271), (657, 292), (679, 292)),
        (frames[3], (591, 292), (612, 281), (612, 303)),
    ]:
        assert frame.get_at(tip) == pygame.Color("white")
        assert frame.get_at(eye1) == frame.get_at(eye2) == pygame.Color("black")
    assert frames[-1].get_at((556, 599)) == pygame.Color("#ff936d")
    assert pygame.image.tobytes(frames[-1], "RGB") == pygame.image.tobytes(frames[-2], "RGB")
