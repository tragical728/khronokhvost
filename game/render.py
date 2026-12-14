"""Окно Хронохвоста: поле, змейка, панель и экраны."""

import math
import random
from pathlib import Path

import pygame

from game.settings import DEATH_PAUSE
from game.storage import StorageError, best_for_player


FONT_DIR = Path(__file__).resolve().parent / "fonts"

BG = (8, 9, 18)
BOARD = (14, 18, 34)
GRID = (32, 38, 64)
PANEL = (16, 18, 34)
TEXT = (236, 238, 246)
MUTED = (154, 160, 184)
APPLE = (255, 84, 112)
APPLE_LIGHT = (255, 196, 206)
HEAD = (214, 255, 244)
TAIL = (42, 118, 232)
REWIND_HEAD = (255, 214, 255)
REWIND_TAIL = (168, 82, 232)
CHRONO = (198, 132, 255)
CHRONO_TRACK = (46, 36, 72)
GOLD = (255, 206, 108)
DANGER = (255, 104, 120)
CARD = (18, 20, 38)
WHITE = (255, 255, 255)
EYE = (18, 22, 36)


def _lerp(start, end, factor):
    factor = max(0.0, min(1.0, factor))
    return tuple(int(start[channel] + (end[channel] - start[channel]) * factor) for channel in range(3))


def _load_font(filename, size):
    path = FONT_DIR / filename
    if path.exists():
        return pygame.font.Font(str(path), size)
    bold = "Bold" in filename
    return pygame.font.SysFont("arial", size, bold=bold)


class Renderer:
    """Рисует один кадр. Правила игры не меняет.

    Шрифт PT Sans лежит рядом с модулем, чтобы кириллица
    выглядела одинаково на macOS, Windows и Linux.
    """

    def __init__(self):
        self.fonts = None
        self.stars = None
        self.star_window = None
        self.record = None
        self.record_key = None

    def draw(self, screen, session, layout):
        """Нарисовать сессию на поверхность.

        Args:
            screen: Поверхность Pygame размером с окно.
            session: Текущая ``GameSession``.
            layout: Геометрия из ``compute_layout``.
        """

        self._ensure(layout, session)
        offset = self._shake(session)
        self._background(screen, layout)
        self._board(screen, session, layout, offset)
        self._panel(screen, session, layout)
        self._overlay(screen, session, layout)

    def _ensure(self, layout, session):
        if self.fonts is None:
            pygame.font.init()
            self.fonts = {
                "title": _load_font("PTSans-Bold.ttf", 30),
                "score": _load_font("PTSans-Bold.ttf", 58),
                "card": _load_font("PTSans-Bold.ttf", 40),
                "ui": _load_font("PTSans-Regular.ttf", 20),
                "small": _load_font("PTSans-Regular.ttf", 16),
                "tiny": _load_font("PTSans-Regular.ttf", 15),
            }
        if self.stars is None or self.star_window != layout.window:
            generator = random.Random(7)
            width, height = layout.window
            self.stars = [
                (generator.randrange(width), generator.randrange(height), generator.choice((1, 1, 2)))
                for _ in range(56)
            ]
            self.star_window = layout.window
        key = (str(session.results_path), session.player)
        if key != self.record_key:
            self.record_key = key
            try:
                self.record = best_for_player(session.results_path, session.player)
            except StorageError:
                self.record = None

    def _shake(self, session):
        if session.phase != "dying":
            return (0, 0)
        magnitude = 4 * max(session.dying_for, 0.0) / DEATH_PAUSE
        return (
            int(math.sin(session.anim * 55) * magnitude),
            int(math.cos(session.anim * 47) * magnitude),
        )

    def _text(self, screen, font_key, value, color, pos):
        image = self.fonts[font_key].render(str(value), True, color)
        screen.blit(image, pos)
        return image.get_rect(topleft=pos)

    def _center_text(self, screen, font_key, value, color, center):
        image = self.fonts[font_key].render(str(value), True, color)
        rect = image.get_rect(center=center)
        screen.blit(image, rect)
        return rect

    def _background(self, screen, layout):
        screen.fill(BG)
        for x, y, radius in self.stars:
            shade = 70 + radius * 30
            pygame.draw.circle(screen, (shade, shade, shade + 16), (x, y), radius)

    def _board(self, screen, session, layout, offset):
        ox, oy = offset
        width = layout.cell * layout.grid_width
        height = layout.cell * layout.grid_height
        plate = pygame.Rect(layout.board_x + ox - 10, layout.board_y + oy - 10, width + 20, height + 20)
        pygame.draw.rect(screen, BOARD, plate, border_radius=20)
        border = CHRONO if session.rewinding else (42, 50, 82)
        pygame.draw.rect(screen, border, plate, width=2, border_radius=20)
        self._grid(screen, layout, ox, oy)
        self._ghost(screen, session, layout, ox, oy)
        if session.board.apple is not None:
            self._apple(screen, session, layout, ox, oy)
        self._sparks(screen, session, layout, ox, oy)
        self._snake(screen, session, layout, ox, oy)
        if session.phase == "dying":
            self._death(screen, session, layout, plate)
        if session.round_banner > 0 and session.phase == "playing":
            number = session.attempts_total - session.attempts_left + 1
            label = "Попытка {0} из {1}".format(number, session.attempts_total)
            center = (plate.centerx, plate.top + 28)
            self._pill(screen, label, center, "small", TEXT, (28, 24, 58))

    def _grid(self, screen, layout, ox, oy):
        for x in range(layout.grid_width + 1):
            px = layout.board_x + ox + x * layout.cell
            top = layout.board_y + oy
            bottom = top + layout.grid_height * layout.cell
            pygame.draw.line(screen, GRID, (px, top), (px, bottom))
        for y in range(layout.grid_height + 1):
            py = layout.board_y + oy + y * layout.cell
            left = layout.board_x + ox
            right = left + layout.grid_width * layout.cell
            pygame.draw.line(screen, GRID, (left, py), (right, py))

    def _point(self, layout, x, y, ox, oy):
        cx, cy = layout.cell_center(x, y)
        return (int(cx + ox), int(cy + oy))

    def _ghost(self, screen, session, layout, ox, oy):
        if not session.ghost_body or session.ghost_ttl <= 0:
            return
        alpha = int(150 * session.ghost_ttl / 0.35)
        radius = max(4, int(layout.cell * 0.28))
        for cell in session.ghost_body:
            center = self._point(layout, cell[0], cell[1], ox, oy)
            glow = pygame.Surface((radius * 4, radius * 4), pygame.SRCALPHA)
            pygame.draw.circle(glow, (188, 130, 255, alpha), (radius * 2, radius * 2), radius)
            screen.blit(glow, (center[0] - radius * 2, center[1] - radius * 2))

    def _apple(self, screen, session, layout, ox, oy):
        pulse = 1.0 + 0.08 * math.sin(session.anim * 5)
        radius = max(4, int(layout.cell * 0.30 * pulse))
        center = self._point(layout, session.board.apple[0], session.board.apple[1], ox, oy)
        pygame.draw.circle(screen, APPLE, center, radius)
        highlight = (center[0] - radius // 3, center[1] - radius // 3)
        pygame.draw.circle(screen, APPLE_LIGHT, highlight, max(2, radius // 3))
        stem_top = (center[0], center[1] - radius - 4)
        stem_bottom = (center[0], center[1] - radius + 2)
        pygame.draw.line(screen, (122, 78, 48), stem_bottom, stem_top, 2)
        leaf = pygame.Rect(center[0] + 1, center[1] - radius - 8, 9, 6)
        pygame.draw.ellipse(screen, (72, 186, 104), leaf)

    def _sparks(self, screen, session, layout, ox, oy):
        for spark in session.sparks:
            life = max(0.0, spark["ttl"] / 0.32)
            center = self._point(layout, spark["x"] - 0.5, spark["y"] - 0.5, ox, oy)
            radius = max(1, int(layout.cell * 0.12 * life))
            pygame.draw.circle(screen, _lerp(GOLD, APPLE, 1.0 - life), center, radius)

    def _snake(self, screen, session, layout, ox, oy):
        body = session.board.snake.body
        count = len(body)
        if session.rewinding:
            head_color, tail_color = REWIND_HEAD, REWIND_TAIL
        else:
            head_color, tail_color = HEAD, TAIL
        centers = []
        colors = []
        radii = []
        for index, cell in enumerate(body):
            factor = index / max(1, count - 1)
            centers.append(self._point(layout, cell[0], cell[1], ox, oy))
            colors.append(_lerp(head_color, tail_color, factor))
            radii.append(max(4, int(layout.cell * (0.44 - 0.12 * factor))))
        for index in range(count - 1, 0, -1):
            width = max(3, radii[index] * 2 - 2)
            pygame.draw.line(screen, colors[index], centers[index], centers[index - 1], width)
        for index in range(count - 1, -1, -1):
            pygame.draw.circle(screen, colors[index], centers[index], radii[index])
        self._eyes(screen, session.board.snake, centers[0], radii[0])

    def _eyes(self, screen, snake, center, radius):
        dx, dy = snake.direction.delta
        px, py = -dy, dx
        spread = radius * 0.38
        forward = radius * 0.22
        pupil_shift = radius * 0.08
        eye_radius = max(2, int(radius * 0.24))
        pupil_radius = max(1, int(eye_radius * 0.55))
        cx, cy = center
        for sign in (-1, 1):
            ex = int(cx + dx * forward + px * spread * sign)
            ey = int(cy + dy * forward + py * spread * sign)
            pygame.draw.circle(screen, WHITE, (ex, ey), eye_radius)
            pygame.draw.circle(
                screen,
                EYE,
                (int(ex + dx * pupil_shift), int(ey + dy * pupil_shift)),
                pupil_radius,
            )

    def _death(self, screen, session, layout, plate):
        flash = pygame.Surface((plate.width, plate.height), pygame.SRCALPHA)
        alpha = int(48 * max(session.dying_for, 0.0) / DEATH_PAUSE)
        flash.fill((255, 70, 90, alpha))
        screen.blit(flash, plate.topleft)
        if session.chrono.can_rewind():
            label, fg, bg = "ПРОБЕЛ — отменить гибель", TEXT, (92, 32, 78)
        else:
            label, fg, bg = "заряд кончился", TEXT, (92, 32, 48)
        self._pill(screen, label, (plate.centerx, plate.bottom - 28), "small", fg, bg)

    def _panel(self, screen, session, layout):
        rect = pygame.Rect(layout.panel_x, layout.panel_y, layout.panel_w, layout.panel_h)
        pygame.draw.rect(screen, PANEL, rect, border_radius=22)
        left = rect.x + 24
        y = rect.y + 26
        self._text(screen, "title", "ХРОНОХВОСТ", CHRONO, (left, y))
        y += 46
        self._text(screen, "tiny", "игрок", MUTED, (left, y))
        y += 20
        self._text(screen, "ui", session.player, TEXT, (left, y))
        y += 32
        speed = "{0} · {1:g} ход/с".format(session.difficulty.title, session.speed)
        self._text(screen, "tiny", speed, MUTED, (left, y))
        y += 36
        self._text(screen, "tiny", "счёт", MUTED, (left, y))
        y += 16
        self._text(screen, "score", str(session.board.score), TEXT, (left, y))
        y += 68
        if self.record is not None:
            self._text(screen, "tiny", "рекорд  {0}".format(int(self.record)), GOLD, (left, y))
            y += 28
        length = "длина  {0}".format(len(session.board.snake.body))
        self._text(screen, "ui", length, TEXT, (left, y))
        y += 34
        self._text(screen, "tiny", "попытки", MUTED, (left, y + 4))
        self._attempts(screen, session, left + 92, y + 8)
        self._chrono_meter(screen, session, rect)
        self._controls(screen, rect)

    def _attempts(self, screen, session, x, y):
        for index in range(session.attempts_total):
            center = (x + index * 22, y)
            if index < session.attempts_left:
                pygame.draw.circle(screen, CHRONO, center, 7)
            else:
                pygame.draw.circle(screen, MUTED, center, 7, 2)

    def _chrono_meter(self, screen, session, rect):
        center = (rect.centerx, rect.bottom - 214)
        radius = 42
        color = GOLD if session.rewinding else CHRONO
        self._ring(screen, center, radius, 8, session.chrono.charge, color, CHRONO_TRACK)
        steps = session.chrono.steps_left()
        self._center_text(screen, "ui", str(steps), TEXT, center)
        self._center_text(screen, "tiny", "ходов назад", MUTED, (center[0], center[1] + radius + 16))
        self._center_text(screen, "tiny", "хроносдвиг", CHRONO, (center[0], center[1] - radius - 16))
        stats = "яблок {0}    откатов {1}".format(session.apples, session.total_rewinds)
        self._center_text(screen, "tiny", stats, MUTED, (center[0], center[1] + radius + 38))

    def _ring(self, screen, center, radius, width, fraction, color, track):
        pygame.draw.circle(screen, track, center, radius, width)
        fraction = max(0.0, min(0.999, fraction))
        if fraction <= 0:
            return
        stop = -math.pi / 2
        start = stop - fraction * math.tau
        box = pygame.Rect(0, 0, radius * 2, radius * 2)
        box.center = center
        pygame.draw.arc(screen, color, box, start, stop, width)

    def _controls(self, screen, rect):
        lines = (
            "стрелки или WASD — ход",
            "пробел — откат",
            "P — пауза    Esc — выход",
        )
        y = rect.bottom - 28 - 22 * (len(lines) - 1)
        for line in lines:
            self._center_text(screen, "tiny", line, MUTED, (rect.centerx, y))
            y += 22

    def _overlay(self, screen, session, layout):
        if session.phase == "menu":
            self._menu(screen, session, layout)
        elif session.phase == "paused":
            center = self._board_center(layout)
            self._pill(screen, "ПАУЗА", center, "ui", TEXT, CARD)
        elif session.phase == "over" and session.outcome != "quit":
            self._game_over(screen, session, layout)

    def _board_center(self, layout):
        return (
            layout.board_x + layout.cell * layout.grid_width // 2,
            layout.board_y + layout.cell * layout.grid_height // 2,
        )

    def _shade(self, screen, layout):
        # Затемняется только поле, панель со счётом остаётся читаемой.
        width = max(1, layout.panel_x - 10)
        shade = pygame.Surface((width, screen.get_height()), pygame.SRCALPHA)
        shade.fill((6, 7, 14, 150))
        screen.blit(shade, (0, 0))

    def _card(self, screen, layout, size):
        rect = pygame.Rect(0, 0, size[0], size[1])
        rect.center = self._board_center(layout)
        pygame.draw.rect(screen, CARD, rect, border_radius=24)
        pygame.draw.rect(screen, CHRONO, rect, width=2, border_radius=24)
        return rect

    def _menu(self, screen, session, layout):
        self._shade(screen, layout)
        rect = self._card(screen, layout, (460, 300))
        self._center_text(screen, "card", "ХРОНОХВОСТ", CHRONO, (rect.centerx, rect.top + 58))
        self._center_text(
            screen,
            "ui",
            "Откатите ошибку, пока есть заряд",
            TEXT,
            (rect.centerx, rect.top + 108),
        )
        lines = (
            "игрок  {0}".format(session.player),
            "{0} · {1:g} ход/с · попыток {2}".format(
                session.difficulty.title,
                session.speed,
                session.attempts_total,
            ),
        )
        y = rect.top + 156
        for line in lines:
            self._center_text(screen, "small", line, MUTED, (rect.centerx, y))
            y += 28
        self._pill(screen, "ПРОБЕЛ — НАЧАТЬ", (rect.centerx, rect.bottom - 48), "ui", (24, 16, 40), GOLD)

    def _game_over(self, screen, session, layout):
        self._shade(screen, layout)
        rect = self._card(screen, layout, (460, 340))
        if session.outcome == "cleared":
            title = "ПОЛЕ СОБРАНО"
        else:
            title = "ХВОСТ ОБОРВАЛСЯ"
        self._center_text(screen, "card", title, TEXT, (rect.centerx, rect.top + 58))
        self._center_text(screen, "score", str(session.best_score), GOLD, (rect.centerx, rect.top + 140))
        details = "яблок {0}   откатов {1}   длина {2}".format(
            session.apples,
            session.total_rewinds,
            session.max_length,
        )
        self._center_text(screen, "small", details, MUTED, (rect.centerx, rect.top + 200))
        if session.save_error:
            note = "не удалось записать результат"
        else:
            note = "результат записан в JSON"
        self._center_text(screen, "small", note, TEXT, (rect.centerx, rect.top + 244))
        self._center_text(screen, "tiny", "Esc — закрыть", MUTED, (rect.centerx, rect.bottom - 42))

    def _pill(self, screen, text, center, font_key, fg, bg):
        image = self.fonts[font_key].render(text, True, fg)
        rect = image.get_rect(center=center)
        box = rect.inflate(28, 16)
        pygame.draw.rect(screen, bg, box, border_radius=box.height // 2)
        screen.blit(image, rect)
