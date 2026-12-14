"""Хроносдвиг: стек снимков поля и заряд отката."""

from dataclasses import dataclass

from game.board import BoardState


@dataclass(frozen=True)
class Frame:
    """Один кадр истории.

    Attributes:
        state: Поле в этот момент.
        charge: Заряд после этого хода, ещё без платы за откат.
    """

    state: BoardState
    charge: float


class ChronoShift:
    """Память партии для отката последних ходов.

    После каждого обычного хода в стек кладётся кадр. Откат снимает
    верхний кадр и возвращает поле к предыдущему.

    Заряд не копируется из старого кадра целиком. Из текущего запаса
    вычитается цена шага и та прибавка, которую дало яблоко на
    отменяемом ходе. Если брать заряд прямо из снимка, один и тот же
    полный заряд позволял бы перемотать всю партию.

    Args:
        cost: Цена одного шага отката, доля от 0 до 1.
        refill: Сколько заряда даёт яблоко.
        capacity: Сколько кадров помнить. Более старые выбрасываются.
        charge: Начальный заряд, обычно полный.
    """

    def __init__(self, cost, refill, capacity=400, charge=1.0):
        self.cost = float(cost)
        self.refill = float(refill)
        self.capacity = capacity
        self.charge = float(charge)
        self.history = []

    def reset(self, charge=1.0):
        """Очистить историю и выставить заряд, например на новой попытке.

        Args:
            charge: Заряд после сброса.
        """

        self.charge = float(charge)
        self.history = []

    def remember(self, board):
        """Запомнить текущее поле вместе с текущим зарядом.

        Args:
            board: Живое поле.
        """

        self.history.append(Frame(state=board.capture(), charge=self.charge))
        extra = len(self.history) - self.capacity
        if extra > 0:
            del self.history[:extra]

    def can_rewind(self):
        """Можно ли отменить хотя бы один ход.

        Returns:
            ``True``, если в истории есть предыдущий кадр и хватает заряда.
        """

        return len(self.history) >= 2 and self.charge + 1e-9 >= self.cost

    def steps_left(self):
        """Сколько шагов отката ещё покроет заряд, без учёта яблок.

        Returns:
            Целое число шагов. Ноль, если заряда меньше цены шага.
        """

        if self.cost <= 0:
            return 0
        return int(self.charge / self.cost + 1e-9)

    def grant_apple(self):
        """Пополнить заряд после съеденного яблока. Выше 1.0 не поднимается."""

        self.charge = min(1.0, self.charge + self.refill)

    def rewind(self, board):
        """Отменить последний запомненный ход.

        Args:
            board: Поле, которое нужно вернуть к предыдущему кадру.

        Returns:
            ``True``, если откат произошёл.
        """

        if not self.can_rewind():
            return False
        current = self.history.pop()
        previous = self.history[-1]
        gained = max(0.0, current.charge - previous.charge)
        self.charge = min(1.0, max(0.0, self.charge - gained - self.cost))
        board.restore(previous.state)
        return True
