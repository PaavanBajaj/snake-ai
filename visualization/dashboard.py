"""Present the caller's Snake frames in the selected Scoreboard dashboard."""

from collections.abc import Mapping
from typing import Any

import pygame
from pygame import freetype

from environment import SnakeState
from .board import BORDER, draw_board
from .history import ScoreHistory
from .plot import render_chart
from .scoreboard import CANVAS, DISPLAY_FACES, MONO_FACES, draw_label, draw_title


class Dashboard:
    """Own the watched window and its frame pacing. The caller owns the game."""

    def __init__(self) -> None:
        pygame.display.init()
        self.screen = pygame.display.set_mode(CANVAS)
        pygame.display.set_caption("Snake episode monitor")
        freetype.init()
        self.display_font = freetype.SysFont(DISPLAY_FACES, 41, bold=True)
        label_font = freetype.SysFont(MONO_FACES, 13, bold=True)
        label_font.origin = True
        self.background = pygame.Surface(CANVAS)
        draw_title(self.background, self.display_font, "Watched episode", 660, 79, 241)
        for label, x, y in (("EPISODE", 660, 179), ("APPLES", 660, 525), ("MOVES", 798, 525)):
            draw_label(self.background, label_font, label, x, y)
        self._plotted = -1

    def present(
        self, state: SnakeState, info: Mapping[str, Any], episode: int, apples: int,
        history: ScoreHistory,
    ) -> None:
        """Show the board after this reset or step, including the last attempted move."""
        if self._plotted != len(history.scores):
            self.background.blit(render_chart(history), (0, 0))
            self.background.fill(BORDER, (600, 101, 320, 1))
            self._plotted = len(history.scores)
        self.screen.blit(self.background, (0, 0))
        self._counter(episode, 80, 189, left=748, right=920, right_align=True)
        self._counter(apples, 70, 592, left=660, right=780)
        self._counter(info["moves"], 70, 592, left=798, right=920)
        draw_board(self.screen.subsurface((660, 223, 260, 260)), state, info)
        pygame.event.pump()
        pygame.display.flip()
        pygame.time.wait(125)  # Hold even the initial and terminal frames for 1/8 second.

    def _counter(
        self, value: int, size: int, baseline: int, *, left: int, right: int,
        right_align: bool = False,
    ) -> None:
        image, ink = self.display_font.render(str(value), "white", size=size)
        if image.get_width() > right - left:
            image = pygame.transform.smoothscale(image, (right - left, image.get_height()))
        x = right - image.get_width() if right_align else left
        self.screen.blit(image, (x, baseline - ink.y))

    def close(self) -> None:
        """Release the display when this viewing ends."""
        pygame.display.quit()

    def wait_after_loss(self) -> None:
        """Keep the last board and score visible until the player dismisses them."""
        self.screen.fill("black", (650, 0, 280, 100))
        self.display_font.render_to(self.screen, (660, 18), "You've lost", "white", size=37)
        self.display_font.render_to(self.screen, (660, 68), "Press Escape to return", "white", size=18)
        final_frame = self.screen.copy()
        pygame.display.flip()
        while True:
            event = pygame.event.wait()
            if event.type in (pygame.QUIT, pygame.WINDOWCLOSE):
                return
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return
            if event.type == pygame.WINDOWEXPOSED:
                self.screen.blit(final_frame, (0, 0))
                pygame.display.flip()

    def close_requested(self) -> bool:
        """Drain window events and report a user-initiated close."""
        return any(event.type in (pygame.QUIT, pygame.WINDOWCLOSE) for event in pygame.event.get())
