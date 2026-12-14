"""Партия: попытки, скорость, откат и момент записи результата."""

import math
import random
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from game.board import Board
from game.chrono import ChronoShift
from game.settings import DEATH_PAUSE, POINTS_PER_APPLE, REWIND_INTERVAL
from game.storage import StorageError, append_result


@dataclass
class Command:
    """Что игрок сделал за один кадр. Поля независимы.

    Attributes:
        direction: Новый курс, если в этот кадр нажали стрелку или WASD.
        rewind: Удерживается ли пробел для отката.
        start: Начать партию с экрана приветствия.
        pause: Переключить паузу. Это разовое нажатие, не удержание.
        quit: Закрыть игру.
    """

    direction: object = None
    rewind: bool = False
    start: bool = False
    pause: bool = False
    quit: bool = False


class GameSession:
    """Одна игровая сессия от экрана приветствия до записи JSON.

    Окно только рисует эту сессию и передаёт ей команды. Счётчик
    кадров и правила живут здесь, поэтому их можно гонять из теста
    без Pygame.

    Args:
        player: Имя игрока для панели и файла результатов.
        difficulty: Выбранная сложность.
        speed: Ходов в секунду.
        attempts: Сколько жизней дано на сессию.
        results_path: Куда дописать JSON по окончании.
        seed: Зерно случайных яблок. ``None`` — системный генератор.
    """

    def __init__(self, player, difficulty, speed, attempts, results_path, seed=None):
        self.player = player
        self.difficulty = difficulty
        self.speed = float(speed)
        self.step_interval = 1.0 / self.speed
        self.attempts_total = int(attempts)
        self.attempts_left = int(attempts)
        self.results_path = Path(results_path)
        self.rng = random.Random(seed)
        self.phase = "menu"
        self.started = False
        self.saved = False
        self.quit_requested = False
        self.outcome = None
        self.started_at = None
        self.elapsed = 0.0
        self.anim = 0.0
        self.apples = 0
        self.best_score = 0
        self.last_score = 0
        self.max_length = 0
        self.total_rewinds = 0
        self.accumulator = 0.0
        self.rewind_acc = 0.0
        self.queued = None
        self.dying_for = 0.0
        self.rewinding = False
        self.ghost_body = None
        self.ghost_ttl = 0.0
        self.sparks = []
        self.round_banner = 0.0
        self.save_error = None
        self.board = None
        self.chrono = None
        self._prepare_round()

    def _prepare_round(self):
        self.board = Board(
            self.difficulty.grid_width,
            self.difficulty.grid_height,
            self.rng,
        )
        self.chrono = ChronoShift(
            cost=self.difficulty.chrono_cost,
            refill=self.difficulty.chrono_refill,
        )
        self.chrono.remember(self.board)
        self.max_length = max(self.max_length, len(self.board.snake.body))
        self.queued = None
        self.accumulator = 0.0
        self.rewind_acc = 0.0
        self.dying_for = 0.0
        self.ghost_body = None
        self.ghost_ttl = 0.0
        self.sparks = []
        if self.started:
            self.round_banner = 1.4

    def start(self):
        """Уйти с экрана приветствия и запустить время партии."""

        if self.phase != "menu":
            return
        self.phase = "playing"
        self.started = True
        self.started_at = datetime.now().astimezone()

    def update(self, dt, command):
        """Продвинуть сессию на один кадр.

        Args:
            dt: Секунды с прошлого кадра.
            command: Ввод за этот кадр.
        """

        dt = max(0.0, min(float(dt), 0.1))
        self.anim += dt
        self.rewinding = False
        self._fade_effects(dt)
        if self.started and self.phase in ("playing", "dying"):
            self.elapsed += dt
        if command.quit:
            self._quit()
            return
        if self.phase == "menu":
            if command.start:
                self.start()
            return
        if self.phase == "over":
            return
        if command.pause and self.phase == "playing":
            self.phase = "paused"
            return
        if command.pause and self.phase == "paused":
            self.phase = "playing"
            return
        if self.phase == "paused":
            return
        if command.direction is not None and self.phase in ("playing", "dying"):
            self._queue(command.direction)
        if command.rewind and self.phase in ("playing", "dying"):
            if self._hold_rewind(dt):
                return
        if self.phase == "dying":
            self.dying_for -= dt
            if self.dying_for <= 0:
                self._lose_attempt()
            return
        if self.phase == "playing":
            self.accumulator += dt
            if self.accumulator >= self.step_interval:
                self.accumulator = 0.0
                self._forward()

    def _fade_effects(self, dt):
        if self.ghost_ttl > 0:
            self.ghost_ttl = max(0.0, self.ghost_ttl - dt)
            if self.ghost_ttl == 0:
                self.ghost_body = None
        if self.round_banner > 0:
            self.round_banner = max(0.0, self.round_banner - dt)
        alive = []
        for spark in self.sparks:
            spark["ttl"] -= dt
            spark["x"] += spark["vx"] * dt
            spark["y"] += spark["vy"] * dt
            if spark["ttl"] > 0:
                alive.append(spark)
        self.sparks = alive

    def _queue(self, direction):
        base = self.queued or self.board.snake.direction
        if direction.is_opposite(base):
            return
        self.queued = direction

    def _hold_rewind(self, dt):
        """Откатить время, пока пробел удерживают и заряд есть.

        Returns:
            ``True``, если обычный ход в этот кадр делать не нужно.
        """

        if not self.chrono.can_rewind():
            return False
        self.rewinding = True
        self.rewind_acc += dt
        if self.rewind_acc >= REWIND_INTERVAL:
            self.rewind_acc = 0.0
            self._try_rewind()
        if self.board.alive and not self.board.won and self.phase == "dying":
            self.phase = "playing"
            self.dying_for = 0.0
        return True

    def _try_rewind(self):
        before_body = tuple(self.board.snake.body)
        before_score = self.board.score
        if not self.chrono.rewind(self.board):
            return False
        if self.board.score < before_score:
            lost = (before_score - self.board.score) // POINTS_PER_APPLE
            self.apples = max(0, self.apples - lost)
        self.total_rewinds += 1
        self.ghost_body = before_body
        self.ghost_ttl = 0.35
        self.sparks = []
        self.best_score = max(self.best_score, self.board.score)
        return True

    def _forward(self):
        direction = self.queued
        self.queued = None
        outcome = self.board.tick(direction)
        if outcome == "eat":
            self.chrono.grant_apple()
            self.apples += 1
            self._spawn_sparks(self.board.snake.head)
        self.max_length = max(self.max_length, len(self.board.snake.body))
        self.best_score = max(self.best_score, self.board.score)
        self.chrono.remember(self.board)
        if outcome == "dead":
            self.phase = "dying"
            self.dying_for = DEATH_PAUSE
            return
        if outcome == "win":
            self.last_score = self.board.score
            self.outcome = "cleared"
            self.phase = "over"
            self._save()

    def _spawn_sparks(self, cell):
        x, y = cell
        for index in range(8):
            angle = index / 8 * math.tau
            self.sparks.append(
                {
                    "x": x + 0.5,
                    "y": y + 0.5,
                    "vx": math.cos(angle) * 7,
                    "vy": math.sin(angle) * 7,
                    "ttl": 0.32,
                }
            )

    def _lose_attempt(self):
        self.last_score = self.board.score
        self.best_score = max(self.best_score, self.last_score)
        self.attempts_left -= 1
        if self.attempts_left <= 0:
            self.outcome = "game_over"
            self.phase = "over"
            self._save()
            return
        self._prepare_round()
        self.phase = "playing"

    def _quit(self):
        self.quit_requested = True
        if self.started and not self.saved:
            self.last_score = self.board.score if self.board else 0
            self.best_score = max(self.best_score, self.last_score)
            self.outcome = "quit"
            self._save()
        self.phase = "over"

    def _save(self):
        if self.saved:
            return
        try:
            append_result(self.results_path, self.to_record())
        except (StorageError, OSError) as error:
            self.save_error = str(error)
        self.saved = True

    def to_record(self):
        """Собрать словарь, который пишется в JSON.

        Returns:
            Итог сессии: игрок, время, сложность, очки, попытки и откаты.
        """

        played_at = self.started_at or datetime.now().astimezone()
        return {
            "player": self.player,
            "played_at": played_at.isoformat(timespec="seconds"),
            "difficulty": self.difficulty.name,
            "speed": self.speed,
            "score": self.best_score,
            "last_score": self.last_score,
            "attempts_total": self.attempts_total,
            "attempts_left": self.attempts_left,
            "deaths": self.attempts_total - self.attempts_left,
            "max_length": self.max_length,
            "apples": self.apples,
            "rewinds": self.total_rewinds,
            "duration_sec": round(self.elapsed, 1),
            "outcome": self.outcome,
        }
