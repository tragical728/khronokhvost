"""Поле: яблоко, стены, хвост и победа."""

import random
import unittest

from game.board import Board
from game.settings import POINTS_PER_APPLE
from game.snake import Direction, Snake


class BoardTest(unittest.TestCase):
    def setUp(self):
        self.board = Board(8, 8, random.Random(1))

    def test_apple_is_not_on_the_snake(self):
        self.assertIsNotNone(self.board.apple)
        self.assertNotIn(self.board.apple, self.board.snake.body)

    def test_same_seed_puts_apple_on_the_same_cell(self):
        other = Board(8, 8, random.Random(1))
        self.assertEqual(self.board.apple, other.apple)

    def test_eating_grows_score_and_length(self):
        self.board.apple = self.board.snake.next_head()
        before = len(self.board.snake.body)
        self.assertEqual(self.board.tick(), "eat")
        self.assertEqual(self.board.score, POINTS_PER_APPLE)
        self.assertEqual(len(self.board.snake.body), before + 1)
        self.assertNotIn(self.board.apple, self.board.snake.body)

    def test_wall_kills(self):
        self.board.snake = Snake([(7, 4), (6, 4), (5, 4)], Direction.RIGHT)
        self.assertEqual(self.board.tick(), "dead")
        self.assertFalse(self.board.alive)

    def test_stepping_on_the_tail_is_allowed(self):
        # Голова идёт вверх в клетку хвоста. Хвост в этот ход освобождается.
        self.board.snake = Snake([(2, 2), (1, 2), (1, 1), (2, 1)], Direction.UP)
        self.board.apple = (0, 0)
        self.assertEqual(self.board.tick(), "move")
        self.assertTrue(self.board.alive)
        self.assertEqual(self.board.snake.head, (2, 1))

    def test_biting_own_body_kills(self):
        self.board.snake = Snake(
            [(0, 0), (1, 0), (1, 1), (0, 1), (0, 2)],
            Direction.DOWN,
        )
        self.board.apple = (7, 7)
        self.assertEqual(self.board.tick(), "dead")

    def test_reverse_command_does_not_turn_around(self):
        head = self.board.snake.head
        self.board.tick(Direction.LEFT)
        self.assertTrue(self.board.alive)
        self.assertEqual(self.board.snake.direction, Direction.RIGHT)
        self.assertNotEqual(self.board.snake.head, head)

    def test_full_board_is_a_win(self):
        free = (2, 0)
        cells = [(x, y) for y in range(6) for x in range(6) if (x, y) != free]
        cells.remove((1, 0))
        board = Board(6, 6, random.Random(0))
        board.snake = Snake([(1, 0)] + cells, Direction.RIGHT)
        board.apple = free
        self.assertEqual(board.tick(), "win")
        self.assertTrue(board.won)
        self.assertEqual(len(board.snake.body), 36)
        self.assertIsNone(board.place_apple())

    def test_restore_brings_back_score_and_apple(self):
        state = self.board.capture()
        self.board.apple = self.board.snake.next_head()
        self.board.tick()
        self.board.restore(state)
        self.assertEqual(self.board.score, state.score)
        self.assertEqual(self.board.apple, state.apple)
        self.assertEqual(tuple(self.board.snake.body), state.body)


if __name__ == "__main__":
    unittest.main()
