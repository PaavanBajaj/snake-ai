"""Play Snake with the arrow keys or WASD in the Scoreboard window."""

import argparse
from collections.abc import Sequence

import pygame

from environment import SnakeEnv
from .scoreboard import CANVAS, END_STATUS, Scoreboard

DIRECTIONS = {
    pygame.K_UP: (0, -1), pygame.K_w: (0, -1),
    pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0),
    pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
    pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0),
}
READY = "Ready"
PLAYING = "Playing"
PAUSED = "Paused"
LOST = "You've lost"

HINTS = {
    READY: ("Arrows / WASD to start",),
    PLAYING: ("Arrows / WASD steer", "Space pauses"),
    PAUSED: ("Space to resume",),
    LOST: ("Press Escape to return",),
}


def _play(env: SnakeEnv, interval_ms: int, seed: int | None, *, hold_on_loss: bool) -> None:
    screen = pygame.display.set_mode(CANVAS)
    pygame.display.set_caption("Keyboard play")
    view = Scoreboard("Keyboard play")
    tick = pygame.event.custom_type()
    _, info = env.reset(seed=seed)
    status = READY
    pending_action = 0

    def present() -> None:
        hints = HINTS.get(status, ("R restarts", "Esc quits"))
        view.draw(screen, env.state, info, status=status, hints=hints)
        pygame.display.flip()

    present()
    while True:
        event = pygame.event.wait()
        previous_status = status
        if event.type in (pygame.QUIT, pygame.WINDOWCLOSE):
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return
            if status == LOST:
                continue
            if event.key == pygame.K_r:
                _, info = env.reset()
                status, pending_action = READY, 0
            elif event.key == pygame.K_SPACE and status in (PLAYING, PAUSED):
                status = PAUSED if status == PLAYING else PLAYING
            elif event.key in DIRECTIONS and status in (READY, PLAYING):
                # Keys name compass directions. SnakeEnv takes an index into
                # straight, right, left for the current heading, which excludes reverse.
                direction = DIRECTIONS[event.key]
                headings = env.state.relative_headings()
                # Keep the first turn until the head moves. Straight leaves room
                # for a turn, and later keys cannot turn twice into the neck.
                if pending_action or direction not in headings:
                    continue
                pending_action = headings.index(direction)
                if status == PLAYING:
                    continue
                status = PLAYING
            else:
                continue
        elif event.type == tick and status == PLAYING:
            _, _, terminated, truncated, info = env.step(pending_action)
            pending_action = 0
            if terminated or truncated:
                reason = info["end_reason"]
                status = LOST if hold_on_loss and reason in ("wall", "body") else END_STATUS[reason]
        elif event.type != pygame.WINDOWEXPOSED:
            continue
        # Only play runs a clock. Clear queued ticks when stopping and
        # give the player a fresh, full interval on first input or resume.
        if status != previous_status:
            pygame.time.set_timer(tick, interval_ms if status == PLAYING else 0)
            if status != PLAYING:
                pygame.event.clear(tick)
        present()


def main(argv: Sequence[str] | None = None) -> None:
    """Open a keyboard game and wait for the first legal direction before moving."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--speed", type=int, default=8, help="Target moves per second (1 to 30, default 8).")
    parser.add_argument("--seed", type=int, help="Seed the first game's apple placement.")
    parser.add_argument("--hold-on-loss", action="store_true", help="wait for Escape after a collision in the club demo")
    args = parser.parse_args(argv)
    if not 1 <= args.speed <= 30:
        parser.error("--speed must be between 1 and 30 moves per second")
    if args.seed is not None and args.seed < 0:
        parser.error("--seed must be a nonnegative integer")
    interval_ms = round(1000 / args.speed)  # Pygame timers use whole milliseconds.

    with SnakeEnv(max_moves_without_food=None) as env:
        try:
            pygame.display.init()
            _play(env, interval_ms, args.seed, hold_on_loss=args.hold_on_loss)
        finally:
            pygame.quit()


if __name__ == "__main__":
    main()
