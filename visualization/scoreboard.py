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


class Scoreboard:
    """Lay out a caller's title, status and controls around a live Snake board."""

    def __init__(self, title: str) -> None:
        """Prepare the fixed type and rules once for this 960 × 640 view."""
        freetype.init()
        self.display_font = freetype.SysFont(
            ("DIN Condensed", "Impact", "Liberation Sans Narrow", "Arial"), 62, bold=True
        )
        self.hint_font = freetype.SysFont(("Helvetica Neue", "Arial", "Liberation Sans"), 17)
        label_font = freetype.SysFont(("Menlo", "Consolas", "DejaVu Sans Mono"), 13, bold=True)
        for font in (self.display_font, self.hint_font, label_font):
            font.origin = True  # The reference gives text baselines, including descenders.

        self.background = pygame.Surface(CANVAS)
        self.background.fill("black")
        title_image, ink = self.display_font.render(title, "white")
        title_image = pygame.transform.smoothscale(title_image, (269, title_image.get_height()))
        self.background.blit(title_image, (40, 86 - ink.y))
        for y in (165, 512):
            self.background.fill(BORDER, (40, y, 272, 1))
        for label, y in (("APPLES", 216), ("MOVES", 355)):
            # The mock uses 13 px monospace labels with 1.2 px of extra letter spacing.
            advance = label_font.get_metrics("M")[0][4] + 1.2
            for i, letter in enumerate(label):
                x = 40 + round(i * advance)
                label_font.render_to(self.background, (x, y), letter, SECONDARY)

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
