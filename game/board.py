"""Игровое поле: змейка, яблоко и один ход по правилам."""

import random
from dataclasses import dataclass
from typing import Optional

from game.settings import POINTS_PER_APPLE
from game.snake import Direction, Snake


@dataclass(frozen=True)
class BoardState:
    """Снимок поля, который можно восстановить при откате.

    Attributes:
        body: Клетки змейки от головы к хвосту.
        direction: Курс головы.
        apple: Клетка яблока или ``None``, если поле заполнено.
        score: Очки на этот момент.
        alive: Жива ли змейка.
        won: Заполнено ли поле целиком.
    """

    body: tuple
    direction: Direction
    apple: Optional[tuple]
    score: int
    alive: bool
    won: bool


class Board:
    """Прямоугольное поле без отрисовки.

    Args:
        width: Ширина в клетках, не меньше 6.
        height: Высота в клетках, не меньше 6.
        rng: Генератор случайных чисел. Его передают снаружи,
            чтобы тесты могли зафиксировать положение яблок.
        snake: Готовая змейка. Если не передана, появляется в центре.
    """

    def __init__(self, width, height, rng=None, snake=None):
        if width < 6 or height < 6:
            raise ValueError("поле должно быть хотя бы 6 на 6")
        self.width = width
        self.height = height
        self.rng = rng or random.Random()
        if snake is None:
            center_x = width // 2
            center_y = height // 2
            snake = Snake(
                [
                    (center_x, center_y),
                    (center_x - 1, center_y),
                    (center_x - 2, center_y),
                ],
                Direction.RIGHT,
            )
        self.snake = snake
        self.score = 0
        self.alive = True
        self.won = False
        self.apple = self.place_apple()

    def place_apple(self):
        """Поставить яблоко на случайную свободную клетку.

        Returns:
            Координаты яблока или ``None``, если свободных клеток нет.
        """

        occupied = set(self.snake.body)
        free = [
            (x, y)
            for y in range(self.height)
            for x in range(self.width)
            if (x, y) not in occupied
        ]
        if not free:
            return None
        return self.rng.choice(free)

    def capture(self):
        """Снять копию поля, не связанную с живыми списками."""

        apple = None if self.apple is None else tuple(self.apple)
        return BoardState(
            body=tuple(self.snake.body),
            direction=self.snake.direction,
            apple=apple,
            score=self.score,
            alive=self.alive,
            won=self.won,
        )

    def restore(self, state):
        """Вернуть поле к снимку.

        Args:
            state: Снимок, который раньше вернул ``capture``.
        """

        self.snake.body = list(state.body)
        self.snake.direction = state.direction
        self.apple = None if state.apple is None else tuple(state.apple)
        self.score = state.score
        self.alive = state.alive
        self.won = state.won

    def tick(self, direction=None):
        """Сделать один ход.

        Хвост на этом же ходе освобождает клетку, поэтому встать
        на собственный хвост можно. Если ход съедает яблоко, хвост
        остаётся, и эта клетка уже занята.

        Args:
            direction: Новый курс. ``None`` оставляет прежний.

        Returns:
            ``idle``, если партия уже кончилась; ``dead`` при ударе;
            ``win``, если после яблока не осталось места; ``eat``,
            если яблоко съедено; иначе ``move``.
        """

        if not self.alive or self.won:
            return "idle"
        self.snake.turn(direction)
        nxt = self.snake.next_head()
        if not self._inside(nxt):
            self.alive = False
            return "dead"
        will_eat = self.apple is not None and nxt == self.apple
        solid = self.snake.body if will_eat else self.snake.body[:-1]
        if nxt in solid:
            self.alive = False
            return "dead"
        self.snake.step(grow=will_eat)
        if not will_eat:
            return "move"
        self.score += POINTS_PER_APPLE
        self.apple = self.place_apple()
        if self.apple is None:
            self.won = True
            return "win"
        return "eat"

    def _inside(self, cell):
        x, y = cell
        return 0 <= x < self.width and 0 <= y < self.height
