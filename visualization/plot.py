"""Draw the Scoreboard's chart from completed episodes."""

import argparse
import math
from collections.abc import Sequence

import pygame
from pygame import freetype

from .board import BORDER, FOOD, GRID
from .history import WINDOW, ScoreHistory
from .scoreboard import DISPLAY_FACES, MONO_FACES, SANS_FACES, SECONDARY, draw_title

CHART_SIZE = (640, 640)
SCORE = "#AAB49E"
LEFT, RIGHT, TOP, BOTTOM = 72, 596, 189, 483
Point = tuple[int, int]


def _tick_step(target: float) -> int:
    """Choose a round, whole-number interval for the available axis space."""
    unit = int(10 ** max(0, math.floor(math.log10(target))))
    return next(n * unit for n in (1, 2, 4, 5, 10) if n * unit >= target)


def _draw_mean(surface: pygame.Surface, points: Sequence[Point]) -> None:
    if points and all(point == points[0] for point in points):
        # The first full window, or several windows at the same pixel, still has a value.
        pygame.draw.circle(surface, FOOD, points[0], 2)
        return
    phase = 0.0
    for start, end in zip(points, points[1:]):
        a, b = pygame.Vector2(start), pygame.Vector2(end)
        length = a.distance_to(b)
        if length == 0:
            continue
        # Carry the 7 px dash / 5 px gap across bends and short segments.
        distance = -phase
        while distance < length:
            stop = min(distance + 7, length)
            if stop > 0:
                pygame.draw.line(surface, FOOD, a.lerp(b, max(0, distance) / length),
                                 a.lerp(b, stop / length), 3)
            distance += 12
        phase = (phase + length) % 12


def render_chart(history: ScoreHistory) -> pygame.Surface:
    """Render the same completed scores, axes and key for live and post-run views."""
    freetype.init()
    surface = pygame.Surface(CHART_SIZE)
    title = freetype.SysFont(DISPLAY_FACES, 64, bold=True)
    axis = freetype.SysFont(MONO_FACES, 14)
    axis.origin = True
    draw_title(surface, title, "Score history", 40, 83, 285)
    surface.fill(BORDER, (40, 101, 560, 1))

    def label(text: str, x: int, y: int, align: float = 0, size: int = 14) -> None:
        width = axis.get_rect(text, size=size).width
        axis.render_to(surface, (x - round(width * align), y), text, SECONDARY, size=size)

    pygame.draw.line(surface, SCORE, (40, 139), (68, 139), 2)
    label("Score", 76, 144)
    _draw_mean(surface, [(152, 139), (182, 139)])
    label(f"{WINDOW}-ep mean", 190, 144)
    label("Apples", 40, 167, size=15)
    label("Completed episode", 600, 554, align=1, size=15)

    last = max(20, history.scores[-1][0]) if history.scores else 20
    peak = max((apples for _, apples in history.scores), default=12)
    y_step = _tick_step(max(1, peak) / 3)
    ceiling = max(1, math.ceil(peak / y_step)) * y_step

    def position(episode: int, apples: float) -> Point:
        return (LEFT + round((episode - 1) / (last - 1) * (RIGHT - LEFT)),
                BOTTOM - round(apples / ceiling * (BOTTOM - TOP)))

    raw = [position(episode, apples) for episode, apples in history.scores]
    if len(raw) > 1:
        pygame.draw.polygon(surface, "#10150D", [(raw[0][0], BOTTOM), *raw, (raw[-1][0], BOTTOM)])
    for value in range(0, ceiling + 1, y_step):
        _, y = position(1, value)
        pygame.draw.line(surface, GRID if value else BORDER, (LEFT, y), (RIGHT, y))
        label(str(value), 60, y + 4, align=1)
    x_step = 10 if last == 20 else _tick_step(last / 5)
    for episode in [1, *range(x_step, last - x_step // 2 + 1, x_step), last]:
        x, _ = position(episode, 0)
        pygame.draw.line(surface, BORDER, (x, BOTTOM), (x, BOTTOM + 5))
        label(str(episode), x, 508, align=0.5)

    if not raw:
        font = freetype.SysFont(SANS_FACES, 16)
        image, ink = font.render("No completed episodes", SECONDARY)
        surface.blit(image, (334 - image.get_width() // 2, 341 - ink.y))
        return surface

    if len(raw) > 1:
        pygame.draw.lines(surface, SCORE, False, raw, 2)
    pygame.draw.circle(surface, SCORE, raw[-1], 4)
    pygame.draw.circle(surface, "black", raw[-1], 2)
    _draw_mean(surface, [position(episode, mean) for episode, mean in history.means])
    return surface


def main() -> None:
    """Open a score chart for completed episodes until its window closes."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", help="episode CSV from the monitor, trainer, or benchmark")
    parser.add_argument("--agent", help="select a policy from a multi-agent benchmark")
    args = parser.parse_args()
    try:
        history = ScoreHistory.from_csv(args.csv, agent=args.agent)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    chart = render_chart(history)
    pygame.display.init()
    try:
        screen = pygame.display.set_mode(chart.get_size())
        pygame.display.set_caption("Snake score history")
        screen.blit(chart, (0, 0))
        pygame.display.flip()
        while True:
            event = pygame.event.wait()
            if event.type in (pygame.QUIT, pygame.WINDOWCLOSE):
                return
            if event.type == pygame.WINDOWEXPOSED:
                screen.blit(chart, (0, 0))
                pygame.display.flip()
    finally:
        pygame.display.quit()


if __name__ == "__main__":
    main()
