"""Step through a reproducible episode in a desktop Pygame window."""

import pygame

from environment import SnakeEnv
from .scoreboard import CANVAS, Scoreboard

END_STATUS = {
    "wall": "Wall hit", "body": "Body hit", "win": "Board cleared", "no_food": "Move limit",
}


def main() -> None:
    """Show the starting board, sample one move per Space press, and hold the final board."""
    env = SnakeEnv()
    try:
        pygame.display.init()
        screen = pygame.display.set_mode(CANVAS)
        pygame.display.set_caption("Snake episode")
        view = Scoreboard("Snake episode")
        _, info = env.reset(seed=15)
        env.action_space.seed(15)
        done = False

        def present() -> None:
            if done:
                status = END_STATUS[info["end_reason"]]
                hints: tuple[str, ...] = ("Close window to exit",)
            else:
                status = "Playing" if info["moves"] else "Ready"
                hints = ("Space advances one move", "Close window to exit")
            view.draw(screen, env.state, info, status=status, hints=hints)
            pygame.display.flip()

        present()
        while True:
            event = pygame.event.wait()
            if event.type == pygame.QUIT:
                return
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE and not done:
                # Only this caller chooses an action or advances the environment.
                _, _, terminated, truncated, info = env.step(env.action_space.sample())
                done = terminated or truncated
            elif event.type != pygame.WINDOWEXPOSED:
                continue
            present()  # Uncovering the window simply repaints the same snapshot.
    finally:
        env.close()
        pygame.quit()


if __name__ == "__main__":
    main()
