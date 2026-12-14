"""Направление и тело змейки. Поле и яблоко сюда не входят."""

from enum import Enum


class Direction(Enum):
    """Куда смотрит голова. Ось Y растёт вниз, как на экране."""

    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

    @property
    def delta(self):
        """Сдвиг клетки за один ход: ``(dx, dy)``."""

        return self.value

    def is_opposite(self, other):
        """Проверить, что два курса смотрят друг на друга.

        Args:
            other: Второе направление.

        Returns:
            ``True``, если это разворот на 180 градусов.
        """

        dx, dy = self.delta
        ox, oy = other.delta
        return (dx, dy) == (-ox, -oy)


class Snake:
    """Змейка: список клеток, голова — первый элемент.

    Args:
        body: Клетки от головы к хвосту, каждая пара ``(x, y)``.
        direction: Куда пойдёт голова на следующем ходе.
    """

    def __init__(self, body, direction):
        if not body:
            raise ValueError("у змейки должна быть хотя бы голова")
        self.body = [tuple(cell) for cell in body]
        self.direction = direction

    @property
    def head(self):
        """Клетка, в которой сейчас голова."""

        return self.body[0]

    def turn(self, direction):
        """Поменять курс.

        Разворот назад игнорируется, если за головой уже есть хвост:
        иначе змейка сразу бы въехала в себя. Пока змейка из одной
        клетки, разворот безопасен.

        Args:
            direction: Новый курс или ``None``, если игрок ничего не жал.
        """

        if direction is None:
            return
        if len(self.body) > 1 and direction.is_opposite(self.direction):
            return
        self.direction = direction

    def next_head(self):
        """Клетка, куда голова встанет на следующем ходе."""

        dx, dy = self.direction.delta
        x, y = self.head
        return (x + dx, y + dy)

    def step(self, grow):
        """Сдвинуть змейку на одну клетку.

        Args:
            grow: Если ``True``, хвост остаётся на месте и змейка длиннее.
        """

        self.body.insert(0, self.next_head())
        if not grow:
            self.body.pop()
