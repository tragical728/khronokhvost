"""Разбор аргументов командной строки."""

import argparse
from pathlib import Path

from game.settings import DIFFICULTIES, get_difficulty, resolve_speed
from game.session import GameSession


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RESULTS = PROJECT_ROOT / "results" / "results.json"


def build_parser():
    """Собрать разборщик аргументов.

    Returns:
        Настроенный ``ArgumentParser``.
    """

    parser = argparse.ArgumentParser(
        prog="main.py",
        description="Хронохвост — змейка, которая умеет отматывать время.",
    )
    parser.add_argument(
        "--player",
        default="Игрок",
        help="имя игрока, попадёт в результаты (по умолчанию: Игрок)",
    )
    parser.add_argument(
        "--difficulty",
        choices=sorted(DIFFICULTIES),
        default="normal",
        help="сложность: easy, normal или hard (по умолчанию: normal)",
    )
    parser.add_argument(
        "--speed",
        type=int,
        default=None,
        help="ходов в секунду от 1 до 30, заменяет скорость сложности",
    )
    parser.add_argument(
        "--attempts",
        type=int,
        default=3,
        help="сколько попыток в сессии, от 1 до 20 (по умолчанию: 3)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="зерно случайных яблок, чтобы повторить ту же раскладку",
    )
    parser.add_argument(
        "--results",
        default=str(DEFAULT_RESULTS),
        help="куда дописывать JSON с результатами",
    )
    return parser


def parse_args(argv=None):
    """Разобрать аргументы запуска.

    Args:
        argv: Список аргументов без имени программы. ``None`` — взять из sys.

    Returns:
        Пространство имён argparse с проверенными значениями.
    """

    parser = build_parser()
    args = parser.parse_args(argv)
    args.player = args.player.strip()
    if not args.player:
        parser.error("имя игрока пустое")
    if len(args.player) > 24:
        parser.error("имя игрока длиннее 24 символов")
    if args.speed is not None and not 1 <= args.speed <= 30:
        parser.error("скорость должна быть от 1 до 30")
    if not 1 <= args.attempts <= 20:
        parser.error("количество попыток должно быть от 1 до 20")
    return args


def session_from_args(args):
    """Собрать сессию из уже разобранных аргументов.

    Args:
        args: Результат ``parse_args``.

    Returns:
        Готовая ``GameSession`` на экране приветствия.
    """

    difficulty = get_difficulty(args.difficulty)
    speed = resolve_speed(difficulty, args.speed)
    return GameSession(
        player=args.player,
        difficulty=difficulty,
        speed=speed,
        attempts=args.attempts,
        results_path=Path(args.results),
        seed=args.seed,
    )
