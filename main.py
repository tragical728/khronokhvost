"""Точка входа Хронохвоста.

Запуск из корня проекта::

    python main.py --player Alex --difficulty hard
"""

from game.cli import parse_args, session_from_args


def main(argv=None):
    """Разобрать аргументы и открыть окно.

    Args:
        argv: Аргументы без имени программы. ``None`` — взять из командной строки.

    Returns:
        Код возврата процесса. ``1``, если не установлен pygame.
    """

    args = parse_args(argv)
    try:
        from game.app import run
    except ImportError:
        print("Не найден pygame. Установите зависимости: pip install -r requirements.txt")
        return 1
    run(session_from_args(args))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
