"""Ходы змейки без поля."""

import unittest

from game.snake import Direction, Snake


class SnakeTest(unittest.TestCase):
    def test_head_moves_by_direction(self):
        snake = Snake([(2, 2), (1, 2), (0, 2)], Direction.RIGHT)
        snake.step(grow=False)
        self.assertEqual(snake.head, (3, 2))
        self.assertEqual(len(snake.body), 3)
        self.assertEqual(snake.body[-1], (1, 2))

    def test_grow_keeps_tail(self):
        snake = Snake([(2, 2), (1, 2), (0, 2)], Direction.RIGHT)
        snake.step(grow=True)
        self.assertEqual(len(snake.body), 4)
        self.assertEqual(snake.body[-1], (0, 2))

    def test_cannot_reverse_into_itself(self):
        snake = Snake([(2, 2), (1, 2), (0, 2)], Direction.RIGHT)
        snake.turn(Direction.LEFT)
        self.assertEqual(snake.direction, Direction.RIGHT)
        snake.turn(Direction.UP)
        self.assertEqual(snake.direction, Direction.UP)

    def test_empty_body_is_rejected(self):
        with self.assertRaises(ValueError):
            Snake([], Direction.RIGHT)


if __name__ == "__main__":
    unittest.main()
