"""Exercise the desktop entry point with real queued SDL events and a manual clock."""

from collections.abc import Iterator

import pygame
import pytest

from environment import SnakeEnv
from visualization.scoreboard import CANVAS, Scoreboard

Script = Iterator[int | pygame.event.Event]


def key(code: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=code)


def run_session(monkeypatch: pytest.MonkeyPatch, inputs: Script, *options: str) -> None:
    from visualization.keyboard import main

    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    timer_event = interval = remainder = 0

    def set_timer(event: int, millis: int) -> None:
        nonlocal timer_event, interval, remainder
        timer_event, interval, remainder = event, millis, 0

    def wait() -> pygame.event.Event:
        nonlocal remainder
        # Deliver all queued events before asking the player script for its next input.
        # Integer inputs elapse virtual milliseconds and post any SDL timer events due.
        while (event := pygame.event.poll()).type == pygame.NOEVENT:
            item = next(inputs)
            if isinstance(item, pygame.event.Event):
                pygame.event.post(item)
            elif interval:
                ticks, remainder = divmod(remainder + item, interval)
                for _ in range(ticks):
                    pygame.event.post(pygame.event.Event(timer_event))
        return event

    monkeypatch.setattr(pygame.time, "set_timer", set_timer)
    monkeypatch.setattr(pygame.event, "wait", wait)
    main(["--seed", "15", *options])
    assert not pygame.display.get_init()
    assert next(inputs, None) is None  # An early quit must not skip the player's checks.


def pixels(surface: pygame.Surface) -> bytes:
    return pygame.image.tobytes(surface, "RGB")


def head_at(col: int, row: int) -> bool:
    # Only the head has a white center in the selected 56 px grid.
    pixel = pygame.display.get_surface().get_at((388 + 56 * col, 68 + 56 * row))
    return pixel == pygame.Color("white")


@pytest.mark.parametrize(("reverse", "start"), [(pygame.K_LEFT, pygame.K_UP), (pygame.K_a, pygame.K_w)])
def test_first_legal_key_starts_the_default_clock(
    monkeypatch: pytest.MonkeyPatch, reverse: int, start: int,
) -> None:
    def inputs() -> Script:
        initial = pixels(pygame.display.get_surface())
        yield 1_000
        yield key(reverse)
        yield 1_000
        assert pixels(pygame.display.get_surface()) == initial
        yield key(start)
        yield 124
        assert head_at(5, 5)
        yield 1  # The default eight moves per second gives the player 125 ms per move.
        assert head_at(5, 4)
        yield key(pygame.K_ESCAPE)

    run_session(monkeypatch, inputs())


@pytest.mark.parametrize("second_key", [pygame.K_LEFT, pygame.K_DOWN])
def test_only_one_turn_between_slow_ticks(monkeypatch: pytest.MonkeyPatch, second_key: int) -> None:
    def inputs() -> Script:
        yield key(pygame.K_d)
        yield 500
        assert head_at(6, 5)
        yield key(pygame.K_RIGHT)  # Straight does not use up this tick's turn.
        yield key(pygame.K_w)
        yield key(second_key)  # Left would double-turn into the neck. Down would replace Up.
        yield 499
        assert head_at(6, 5)
        yield 1
        assert head_at(6, 4)
        yield key(pygame.K_s)  # Now south is the direct reverse of the actual heading.
        yield 500
        assert head_at(6, 3)
        yield key(pygame.K_ESCAPE)

    run_session(monkeypatch, inputs(), "--speed", "2")


def test_pause_resume_and_restart_during_play(monkeypatch: pytest.MonkeyPatch) -> None:
    def inputs() -> Script:
        screen = pygame.display.get_surface()
        rail = screen.subsurface((0, 0, 360, 640))
        initial_rail = pixels(rail)
        yield key(pygame.K_s)
        yield 2_000  # Four moves south, then two west collect seed 15's apple at (3, 9).
        yield key(pygame.K_LEFT)
        yield 1_000
        assert head_at(3, 9)
        yield 450
        yield key(pygame.K_SPACE)
        paused = pixels(screen)
        yield 5_000
        yield key(pygame.K_w)
        yield pygame.event.Event(pygame.WINDOWEXPOSED)
        assert pixels(screen) == paused
        yield key(pygame.K_SPACE)
        yield 499  # Resume grants a full interval even though 450 ms elapsed before pause.
        assert head_at(3, 9)
        yield 1
        assert head_at(2, 9)
        yield key(pygame.K_r)
        yield 2_000
        assert head_at(5, 5)
        assert pixels(rail) == initial_rail  # Ready, zero apples and moves.
        yield key(pygame.K_ESCAPE)

    run_session(monkeypatch, inputs(), "--speed", "2")


def test_wall_holds_the_fatal_move_until_restart(monkeypatch: pytest.MonkeyPatch) -> None:
    def inputs() -> Script:
        # Five straight attempts from (5, 5) reach the right edge and then hit it.
        # Render that independent trace to check the live counts, status and impact together.
        with SnakeEnv() as replay:
            replay.reset(seed=15)
            for _ in range(5):
                _, _, _, _, info = replay.step(0)
            assert info == {"moves": 5, "end_reason": "wall", "attempted_cell": (10, 5)}
            expected = pygame.Surface(CANVAS)
            view = Scoreboard("Keyboard play")
            view.draw(expected, replay.state, info, status="Wall hit", hints=("R restarts", "Esc quits"))
            yield key(pygame.K_RIGHT)
            yield 625
            screen = pygame.display.get_surface()
            assert screen.get_at((919, 348)) == pygame.Color("#ff936d")
            assert pixels(screen) == pixels(expected)
            yield key(pygame.K_UP)
            yield key(pygame.K_SPACE)
            yield 2_000
            yield pygame.event.Event(pygame.WINDOWEXPOSED)
            assert pixels(screen) == pixels(expected)
            yield key(pygame.K_r)
            yield 2_000
            _, info = replay.reset()
            view.draw(expected, replay.state, info, status="Ready", hints=("Arrows / WASD to start",))
            assert pixels(screen) == pixels(expected)
            yield pygame.event.Event(pygame.QUIT)

    run_session(monkeypatch, inputs())


def test_keyboard_can_steer_past_the_training_cutoff(monkeypatch: pytest.MonkeyPatch) -> None:
    def inputs() -> Script:
        # Seed 15 puts the apple at (3, 9), outside this four-cell loop.
        for _ in range(100):
            for code in (pygame.K_w, pygame.K_d, pygame.K_s, pygame.K_a):
                yield key(code)
                yield 125
        assert head_at(5, 5)  # A default training episode would truncate on move 400.
        yield key(pygame.K_UP)
        yield 125
        assert head_at(5, 4)
        yield key(pygame.K_LEFT)  # Leave the loop to show steering still works.
        yield 125
        assert head_at(4, 4)
        yield pygame.event.Event(pygame.WINDOWCLOSE)

    run_session(monkeypatch, inputs())
