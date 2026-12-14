"""Параметры сложности и общие числа игры."""

from dataclasses import dataclass


# Очки за одно яблоко. Длина змейки считается отдельно.
POINTS_PER_APPLE = 10

# Как часто можно отматывать ход, пока пробел удерживают.
REWIND_INTERVAL = 0.05

# Сколько секунд мигает поле после гибели, пока откат ещё возможен.
DEATH_PAUSE = 0.7


@dataclass(frozen=True)
class Difficulty:
    """Набор правил для одного уровня сложности.

    Attributes:
        name: Ключ для командной строки: easy, normal или hard.
        title: Подпись на русском для боковой панели.
        ticks_per_second: Сколько ходов змейка делает за секунду.
        grid_width: Ширина поля в клетках.
        grid_height: Высота поля в клетках.
        chrono_cost: Доля заряда, которую съедает один шаг отката.
        chrono_refill: Доля заряда, которую возвращает съеденное яблоко.
    """

    name: str
    title: str
    ticks_per_second: float
    grid_width: int
    grid_height: int
    chrono_cost: float
    chrono_refill: float


DIFFICULTIES = {
    "easy": Difficulty(
        name="easy",
        title="лёгкая",
        ticks_per_second=7,
        grid_width=14,
        grid_height=14,
        chrono_cost=0.05,
        chrono_refill=0.45,
    ),
    "normal": Difficulty(
        name="normal",
        title="обычная",
        ticks_per_second=10,
        grid_width=18,
        grid_height=18,
        chrono_cost=0.08,
        chrono_refill=0.34,
    ),
    "hard": Difficulty(
        name="hard",
        title="высокая",
        ticks_per_second=14,
        grid_width=22,
        grid_height=22,
        chrono_cost=0.12,
        chrono_refill=0.22,
    ),
}


def get_difficulty(name):
    """Вернуть сложность по имени из командной строки.

    Args:
        name: ``easy``, ``normal`` или ``hard``.

    Returns:
        Настройки сложности.

    Raises:
        KeyError: Если такого уровня нет.
    """

    return DIFFICULTIES[name]


def resolve_speed(difficulty, speed):
    """Выбрать скорость хода.

    Явно переданная скорость заменяет число из сложности.
    Размер поля при этом остаётся от выбранной сложности.

    Args:
        difficulty: Выбранный уровень.
        speed: Ходов в секунду или ``None``, если игрок не задал флаг.

    Returns:
        Сколько ходов змейка делает за секунду.
    """

    if speed is None:
        return float(difficulty.ticks_per_second)
    return float(speed)
