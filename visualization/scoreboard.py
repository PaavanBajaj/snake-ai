"""The large-board Scoreboard layout shared by the episode example and keyboard play."""

from collections.abc import Mapping
from typing import Any

import pygame
from pygame import freetype

from environment import SnakeState
from .board import BORDER, draw_board

CANVAS = (960, 640)
BOARD_REGION = (360, 40, 560, 560)
SECONDARY = "#BBC0B6"
END_STATUS = {
    "wall": "Wall hit", "body": "Body hit", "win": "Board cleared", "no_food": "Move limit",
}
DISPLAY_FACES = ("DIN Condensed", "Impact", "Liberation Sans Narrow", "Arial")
MONO_FACES = ("Menlo", "Consolas", "DejaVu Sans Mono")
SANS_FACES = ("Helvetica Neue", "Arial", "Liberation Sans")


def draw_title(surface: pygame.Surface, font: freetype.Font, title: str,
               x: int, baseline: int, width: int) -> None:
    """Fit the heading to the reference width, including on fallback fonts."""
    image, ink = font.render(title, "white")
    image = pygame.transform.smoothscale(image, (width, image.get_height()))
    surface.blit(image, (x, baseline - ink.y))


def draw_label(surface: pygame.Surface, font: freetype.Font, label: str,
               x: int, baseline: int) -> None:
    """Draw the 13 px counter label with the mock's extra letter spacing."""
    advance = font.get_metrics("M")[0][4] + 1.2
    for i, letter in enumerate(label):
        font.render_to(surface, (x + round(i * advance), baseline), letter, SECONDARY)


class Scoreboard:
    """Lay out a caller's title, status and controls around a live Snake board."""

    def __init__(self, title: str) -> None:
        """Prepare the fixed type and rules once for this 960 × 640 view."""
        freetype.init()
        self.display_font = freetype.SysFont(DISPLAY_FACES, 62, bold=True)
        self.hint_font = freetype.SysFont(SANS_FACES, 17)
        label_font = freetype.SysFont(MONO_FACES, 13, bold=True)
        for font in (self.display_font, self.hint_font, label_font):
            font.origin = True  # The reference gives text baselines, including descenders.

        self.background = pygame.Surface(CANVAS)
        self.background.fill("black")
        draw_title(self.background, self.display_font, title, 40, 86, 269)
        for y in (165, 512):
            self.background.fill(BORDER, (40, y, 272, 1))
        for label, y in (("APPLES", 216), ("MOVES", 355)):
            draw_label(self.background, label_font, label, 40, y)

    def draw(
        self,
        surface: pygame.Surface,
        state: SnakeState,
        info: Mapping[str, Any],
        *,
        status: str,
        hints: tuple[str, ...],
    ) -> None:
        """Paint this snapshot and its move count. The caller presents the frame."""
        surface.blit(self.background, (0, 0))
        self.display_font.render_to(surface, (40, 137), status, "white", size=32)
        apples = len(state.body) - 3  # Each apple adds one cell to the starting three.
        for value, y in ((apples, 298), (info["moves"], 437)):
            self.display_font.render_to(surface, (40, y), str(value), "white", size=88)
        for i, hint in enumerate(hints):
            self.hint_font.render_to(surface, (40, 550 + 26 * i), hint, SECONDARY)
        draw_board(surface.subsurface(BOARD_REGION), state, info)
