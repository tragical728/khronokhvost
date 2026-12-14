"""Цикл Pygame: читает клавиши и просит сессию обновиться."""

import pygame

from game.layout import compute_layout
from game.render import Renderer
from game.session import Command
from game.snake import Direction


def run(session):
    """Открыть окно и крутить партию, пока игрок его не закроет.

    Args:
        session: Уже собранная сессия на экране приветствия.
    """

    pygame.init()
    pygame.display.set_caption("Хронохвост — {0}".format(session.player))
    layout = compute_layout(session.difficulty.grid_width, session.difficulty.grid_height)
    screen = _open_window(layout.window)
    clock = pygame.time.Clock()
    renderer = Renderer()
    space_lock = False
    while True:
        dt = clock.tick(60) / 1000.0
        command, space_lock = _read_command(session, space_lock)
        session.update(dt, command)
        renderer.draw(screen, session, layout)
        pygame.display.flip()
        if session.quit_requested:
            break
    pygame.quit()


def _open_window(size):
    try:
        return pygame.display.set_mode(size, pygame.SCALED)
    except pygame.error:
        return pygame.display.set_mode(size)


def _read_command(session, space_lock):
    """Собрать ввод за кадр.

    Пробел на приветствии начинает игру и не должен в тот же миг
    отматывать время. Поэтому после старта откат включится,
    только когда пробел отпустят и нажмут снова.

    WASD читается и по символу, и по сканкоду: на русской раскладке
    буква другая, а физическая клавиша та же.

    Args:
        session: Текущая сессия, от её фазы зависит смысл пробела.
        space_lock: ``True``, пока пробел, которым начали игру, не отпущен.

    Returns:
        Пара из команды и нового значения ``space_lock``.
    """

    command = Command()
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            command.quit = True
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                command.quit = True
            elif event.key == pygame.K_p:
                command.pause = True
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE) and session.phase == "menu":
                command.start = True
                space_lock = True
            else:
                direction = _direction_from_event(event)
                if direction is not None:
                    command.direction = direction
    space_down = bool(pygame.key.get_pressed()[pygame.K_SPACE])
    if not space_down:
        space_lock = False
    if space_down and not space_lock and session.phase != "menu":
        command.rewind = True
    return command, space_lock


def _direction_from_event(event):
    by_key = {
        pygame.K_UP: Direction.UP,
        pygame.K_DOWN: Direction.DOWN,
        pygame.K_LEFT: Direction.LEFT,
        pygame.K_RIGHT: Direction.RIGHT,
        pygame.K_w: Direction.UP,
        pygame.K_a: Direction.LEFT,
        pygame.K_s: Direction.DOWN,
        pygame.K_d: Direction.RIGHT,
    }
    found = by_key.get(event.key)
    if found is not None:
        return found
    by_scan = _scan_directions()
    return by_scan.get(getattr(event, "scancode", None))


def _scan_directions():
    if _scan_directions.cache is None:
        pairs = (
            ("KSCAN_W", Direction.UP),
            ("KSCAN_A", Direction.LEFT),
            ("KSCAN_S", Direction.DOWN),
            ("KSCAN_D", Direction.RIGHT),
        )
        cache = {}
        for name, direction in pairs:
            code = getattr(pygame, name, None)
            if code is not None:
                cache[code] = direction
        _scan_directions.cache = cache
    return _scan_directions.cache


_scan_directions.cache = None
