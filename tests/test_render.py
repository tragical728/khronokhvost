"""Один кадр рисуется без настоящего окна."""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from game.cli import parse_args, session_from_args
from game.layout import compute_layout
from game.render import Renderer
from game.session import Command


class RenderSmokeTest(unittest.TestCase):
    def test_menu_and_play_frames_can_be_saved(self):
        pygame.init()
        session = session_from_args(
            parse_args(["--player", "Alex", "--difficulty", "normal", "--seed", "2"])
        )
        layout = compute_layout(session.difficulty.grid_width, session.difficulty.grid_height)
        screen = pygame.Surface(layout.window)
        renderer = Renderer()
        renderer.draw(screen, session, layout)
        session.start()
        session.board.apple = session.board.snake.next_head()
        session.update(session.step_interval, Command())
        renderer.draw(screen, session, layout)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "frame.png"
            pygame.image.save(screen, str(target))
            self.assertGreater(target.stat().st_size, 1000)
        pygame.quit()


if __name__ == "__main__":
    unittest.main()
