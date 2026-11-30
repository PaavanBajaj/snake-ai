"""Draw a public Snake snapshot in the board region of either Scoreboard layout."""

from collections.abc import Mapping
from math import ceil, sqrt
from typing import Any

import pygame

from environment import SnakeState
from environment.state import Cell

BODY = "#DDE4D2"
FOOD = "#C6FC58"
BORDER = "#66705E"
GRID = "#2B3029"
IMPACT = "#FF936D"


def _points(
    box: pygame.Rect, shape: tuple[tuple[float, float], ...], heading: Cell = (1, 0)
) -> list[Cell]:
    """Rotate a symbol drawn facing right and fit its points inside one cell."""
    dx, dy = heading
    points = []
    for u, v in shape:
        u, v = u - 0.5, v - 0.5
        x = round((0.5 + u * dx - v * dy) * (box.width - 1))
        y = round((0.5 + u * dy + v * dx) * (box.height - 1))
        points.append((box.x + x, box.y + y))
    return points


def _draw_grid(board: pygame.Surface, spacing: int) -> None:
    width, height = board.get_size()
    # Two pixels of ink followed by four pixels of space in the selected mock.
    for x in range(spacing, width, spacing):
        for y in range(0, height, 6):
            board.fill(GRID, (x, y, 1, 2))
    for y in range(spacing, height, spacing):
        for x in range(0, width, 6):
            board.fill(GRID, (x, y, 2, 1))


def _draw_head(board: pygame.Surface, head: pygame.Rect, heading: Cell) -> None:
    outline = ((0.12, 0.13), (0.56, 0.13), (0.89, 0.5), (0.56, 0.87), (0.12, 0.87))
    pygame.draw.polygon(board, "white", _points(head, outline, heading))
    if head.width >= 8:  # At smaller scales the eyes would erase the point of the head.
        for y in (0.25, 0.65):
            eye = ((0.46, y), (0.56, y), (0.56, y + 0.1), (0.46, y + 0.1))
            pygame.draw.polygon(board, "black", _points(head, eye, heading))


def draw_board(surface: pygame.Surface, state: SnakeState, info: Mapping[str, Any]) -> None:
    """Paint the board region with env.state and the info from its reset or step.

    The caller owns the surface, event loop and game clock. Pass a subsurface
    to leave the surrounding scoreboard or dashboard untouched.
    """
    width, height = surface.get_size()
    if not width or not height:
        return
    # The reference has ten cells per side. Keep that scale for small boards,
    # shrink for larger ones, then center the whole rectangle with square cells.
    fit = min(width / max(10, state.width), height / max(10, state.height))
    cell = int(fit) or fit  # Below one pixel, neighboring cells share screen pixels.
    bounds = pygame.Rect(
        0, 0, min(width, ceil(state.width * cell)), min(height, ceil(state.height * cell))
    )
    bounds.center = surface.get_rect().center
    surface.fill("black")
    board = surface.subsurface(bounds)
    if cell >= 3:  # Denser boards have too few pixels to separate cells with dots.
        _draw_grid(board, int(cell))
    pygame.draw.rect(board, BORDER, board.get_rect(), 1)

    def cell_box(position: Cell) -> pygame.Rect:
        # The subsurface origin is the fitted grid's top left. Columns run right, rows down.
        x, y = position
        side = max(1, int(cell))
        return pygame.Rect(int(x * cell), int(y * cell), side, side)

    boxes = [cell_box(position) for position in state.body]
    # Connect in body order, then cover the neck joint with the directional head.
    pygame.draw.lines(board, BODY, False, [box.center for box in boxes], max(1, round(0.49 * cell)))
    inset = round(0.13 * cell)
    for box in boxes[1:]:
        pygame.draw.rect(board, BODY, box.inflate(-2 * inset, -2 * inset))
    head = boxes[0]
    _draw_head(board, head, state.heading)

    if state.food is not None:
        diamond = ((0.5, 0.22), (0.78, 0.5), (0.5, 0.78), (0.22, 0.5))
        # Pygame measures a diagonal stroke vertically. Convert the mock's perpendicular width.
        food_stroke = max(1, round(0.076 * cell * sqrt(2)))
        pygame.draw.lines(
            board, FOOD, True, _points(cell_box(state.food), diamond), food_stroke
        )

    reason = info["end_reason"]
    stroke = max(1, round(0.08 * cell))
    if reason == "wall":
        # The attempted cell is off-screen. Rotate the bracket onto the struck
        # edge of the last valid head, even when the fatal action was a turn.
        x, y = state.body[0]
        tx, ty = info["attempted_cell"]
        bracket = ((0.9, 0.13), (1.0, 0.13), (1.0, 0.87), (0.9, 0.87))
        pygame.draw.lines(board, IMPACT, False, _points(head, bracket, (tx - x, ty - y)), stroke)
    elif reason == "body":
        target = cell_box(info["attempted_cell"])
        diagonals = (((0.27, 0.27), (0.73, 0.73)), ((0.73, 0.27), (0.27, 0.73)))
        # Paint both black strokes first so the orange cross stays joined in the middle.
        for color, fraction in (("black", 0.19), (IMPACT, 0.08)):
            weight = max(1, round(fraction * cell * sqrt(2)))
            for diagonal in diagonals:
                pygame.draw.lines(board, color, False, _points(target, diagonal), weight)
