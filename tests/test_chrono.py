"""Заряд отката и возврат поля."""

import random
import unittest

from game.board import Board
from game.chrono import ChronoShift
from game.snake import Direction, Snake


def straight_board():
    board = Board(10, 10, random.Random(0))
    board.apple = (0, 0)
    return board


class ChronoShiftTest(unittest.TestCase):
    def test_rewind_cost_stacks(self):
        board = straight_board()
        chrono = ChronoShift(cost=0.1, refill=0.3, charge=1.0)
        chrono.remember(board)
        for _ in range(4):
            self.assertEqual(board.tick(), "move")
            chrono.remember(board)
        for _ in range(4):
            self.assertTrue(chrono.rewind(board))
        self.assertAlmostEqual(chrono.charge, 0.6)
        self.assertFalse(chrono.can_rewind())
        self.assertEqual(board.snake.head, (5, 5))

    def test_cannot_rewind_without_charge(self):
        board = straight_board()
        chrono = ChronoShift(cost=0.2, refill=0.1, charge=0.1)
        chrono.remember(board)
        board.tick()
        chrono.remember(board)
        self.assertFalse(chrono.can_rewind())
        self.assertFalse(chrono.rewind(board))

    def test_rewind_undoes_apple_and_its_charge(self):
        board = straight_board()
        board.apple = board.snake.next_head()
        expected = board.apple
        chrono = ChronoShift(cost=0.1, refill=0.3, charge=0.4)
        chrono.remember(board)
        self.assertEqual(board.tick(), "eat")
        chrono.grant_apple()
        chrono.remember(board)
        self.assertTrue(chrono.rewind(board))
        self.assertEqual(board.score, 0)
        self.assertEqual(board.apple, expected)
        self.assertEqual(len(board.snake.body), 3)
        self.assertAlmostEqual(chrono.charge, 0.3)

    def test_rewind_undoes_death(self):
        board = Board(8, 8, random.Random(0))
        board.snake = Snake([(7, 3), (6, 3), (5, 3)], Direction.RIGHT)
        board.apple = (0, 0)
        chrono = ChronoShift(cost=0.08, refill=0.3, charge=1.0)
        chrono.remember(board)
        self.assertEqual(board.tick(), "dead")
        chrono.remember(board)
        self.assertTrue(chrono.rewind(board))
        self.assertTrue(board.alive)
        self.assertEqual(board.snake.head, (7, 3))

    def test_history_drops_frames_over_capacity(self):
        board = straight_board()
        chrono = ChronoShift(cost=0.01, refill=0.1, capacity=3, charge=1.0)
        chrono.remember(board)
        for _ in range(5):
            board.tick()
            chrono.remember(board)
        self.assertEqual(len(chrono.history), 3)


if __name__ == "__main__":
    unittest.main()
