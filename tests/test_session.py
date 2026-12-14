"""Попытки, откат гибели и запись сессии."""

import json
import tempfile
import unittest
from pathlib import Path

from game.session import Command, GameSession
from game.settings import DEATH_PAUSE, DIFFICULTIES
from game.snake import Direction, Snake


class SessionTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "results.json"
        self.session = GameSession(
            player="Alex",
            difficulty=DIFFICULTIES["normal"],
            speed=10,
            attempts=3,
            results_path=self.path,
            seed=2,
        )

    def tearDown(self):
        self.directory.cleanup()

    def test_menu_quit_does_not_write_a_file(self):
        self.session.update(0.1, Command(quit=True))
        self.assertFalse(self.path.exists())
        self.assertTrue(self.session.quit_requested)

    def test_quit_during_play_saves_the_session(self):
        self.session.start()
        self.session.update(self.session.step_interval, Command())
        self.session.update(0.1, Command(quit=True))
        saved = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["player"], "Alex")
        self.assertEqual(saved[0]["difficulty"], "normal")
        self.assertEqual(saved[0]["outcome"], "quit")
        self.assertEqual(saved[0]["attempts_total"], 3)
        self.assertIn("played_at", saved[0])

    def test_three_deaths_end_the_session(self):
        self.session.start()
        while self.session.phase != "over":
            self._put_at_wall()
            self.session.update(self.session.step_interval, Command())
            self.assertEqual(self.session.phase, "dying")
            self._let_death_finish()
        self.assertEqual(self.session.outcome, "game_over")
        self.assertEqual(self.session.attempts_left, 0)
        saved = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(saved[0]["deaths"], 3)
        self.assertEqual(saved[0]["score"], 0)

    def test_rewinding_an_apple_returns_the_point_and_the_counter(self):
        self.session.start()
        self.session.board.apple = self.session.board.snake.next_head()
        self.session.update(self.session.step_interval, Command())
        self.assertEqual(self.session.apples, 1)
        self.assertEqual(self.session.board.score, 10)
        self.session.update(0.05, Command(rewind=True))
        self.assertEqual(self.session.board.score, 0)
        self.assertEqual(self.session.apples, 0)
        self.assertEqual(self.session.total_rewinds, 1)

    def test_rewind_cancels_death_and_keeps_the_attempt(self):
        self.session.start()
        self._put_at_wall()
        self.session.update(self.session.step_interval, Command())
        self.assertEqual(self.session.phase, "dying")
        self.session.update(0.05, Command(rewind=True))
        self.assertEqual(self.session.phase, "playing")
        self.assertTrue(self.session.board.alive)
        self.assertEqual(self.session.attempts_left, 3)
        self.assertGreaterEqual(self.session.total_rewinds, 1)

    def test_corrupt_results_do_not_get_overwritten(self):
        self.path.write_text("{", encoding="utf-8")
        self.session.start()
        self.session.update(0.1, Command(quit=True))
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{")
        self.assertIsNotNone(self.session.save_error)

    def _put_at_wall(self):
        width = self.session.board.width
        y = self.session.board.height // 2
        self.session.board.snake = Snake(
            [(width - 1, y), (width - 2, y), (width - 3, y)],
            Direction.RIGHT,
        )
        self.session.board.apple = (0, 0)
        self.session.board.alive = True
        self.session.board.won = False
        self.session.chrono.reset(charge=1.0)
        self.session.chrono.remember(self.session.board)
        self.session.queued = None

    def _let_death_finish(self):
        guard = 0
        while self.session.phase == "dying" and guard < 20:
            self.session.update(min(0.1, DEATH_PAUSE), Command())
            guard += 1
        self.assertNotEqual(self.session.phase, "dying")


if __name__ == "__main__":
    unittest.main()
