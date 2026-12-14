"""Аргументы запуска и обязательная точка входа."""

import unittest
from pathlib import Path

from game.cli import parse_args, session_from_args


class CliTest(unittest.TestCase):
    def test_assignment_example(self):
        args = parse_args(["--player", "Alex", "--difficulty", "hard"])
        self.assertEqual(args.player, "Alex")
        self.assertEqual(args.difficulty, "hard")
        self.assertIsNone(args.speed)
        self.assertEqual(args.attempts, 3)

    def test_speed_overrides_difficulty_but_grid_stays(self):
        args = parse_args(
            ["--player", "  Mira  ", "--difficulty", "hard", "--speed", "5", "--attempts", "2"]
        )
        session = session_from_args(args)
        self.assertEqual(session.player, "Mira")
        self.assertEqual(session.speed, 5)
        self.assertEqual(session.difficulty.grid_width, 22)
        self.assertEqual(session.attempts_total, 2)

    def test_default_difficulty_uses_its_own_speed(self):
        session = session_from_args(parse_args(["--difficulty", "easy"]))
        self.assertEqual(session.speed, 7)
        self.assertEqual(session.player, "Игрок")

    def test_unknown_difficulty_is_rejected(self):
        with self.assertRaises(SystemExit):
            parse_args(["--difficulty", "insane"])

    def test_speed_and_attempts_have_bounds(self):
        with self.assertRaises(SystemExit):
            parse_args(["--speed", "0"])
        with self.assertRaises(SystemExit):
            parse_args(["--attempts", "0"])

    def test_blank_player_is_rejected(self):
        with self.assertRaises(SystemExit):
            parse_args(["--player", "   "])

    def test_entrypoint_has_main_guard(self):
        source = Path(__file__).resolve().parents[1].joinpath("main.py").read_text(encoding="utf-8")
        self.assertIn('if __name__ == "__main__":', source)


if __name__ == "__main__":
    unittest.main()
