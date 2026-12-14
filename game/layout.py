"""Размеры окна. Считает клетки в пикселях и не импортирует Pygame."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Layout:
    """Геометрия одного кадра.

    Attributes:
        cell: Сторона клетки в пикселях.
        grid_width: Ширина поля в клетках.
        grid_height: Высота поля в клетках.
        board_x: Левый край поля.
        board_y: Верхний край поля.
        board_px: Квадрат, внутри которого поле выровнено по центру.
        panel_x: Левый край боковой панели.
        panel_y: Верхний край панели.
        panel_w: Ширина панели.
        panel_h: Высота панели.
        window: Пара ``(ширина, высота)`` всего окна.
        margin: Внешний отступ.
    """

    cell: int
    grid_width: int
    grid_height: int
    board_x: int
    board_y: int
    board_px: int
    panel_x: int
    panel_y: int
    panel_w: int
    panel_h: int
    window: tuple
    margin: int

    def cell_top_left(self, x, y):
        """Верхний левый угол клетки в пикселях.

        Args:
            x: Столбец.
            y: Строка.

        Returns:
            Пара ``(пиксель_x, пиксель_y)``.
        """

        return (self.board_x + x * self.cell, self.board_y + y * self.cell)

    def cell_center(self, x, y):
        """Центр клетки в пикселях.

        Args:
            x: Столбец, можно дробный — так рисуются искры.
            y: Строка.

        Returns:
            Пара координат центра.
        """

        return (
            self.board_x + x * self.cell + self.cell / 2,
            self.board_y + y * self.cell + self.cell / 2,
        )


def compute_layout(grid_width, grid_height, board_px=640, panel_w=280, margin=28, gap=20):
    """Подогнать размер клетки под поле и собрать окно.

    Args:
        grid_width: Клеток по горизонтали.
        grid_height: Клеток по вертикали.
        board_px: Сторона квадрата, в который вписывается поле.
        panel_w: Ширина панели счёта.
        margin: Отступ от края окна.
        gap: Зазор между полем и панелью.

    Returns:
        Готовая геометрия.
    """

    cell = min(board_px // grid_width, board_px // grid_height)
    if cell < 8:
        raise ValueError("слишком крупная сетка для окна")
    used_w = cell * grid_width
    used_h = cell * grid_height
    board_x = margin + (board_px - used_w) // 2
    board_y = margin + (board_px - used_h) // 2
    width = margin + board_px + gap + panel_w + margin
    height = margin + board_px + margin
    return Layout(
        cell=cell,
        grid_width=grid_width,
        grid_height=grid_height,
        board_x=board_x,
        board_y=board_y,
        board_px=board_px,
        panel_x=margin + board_px + gap,
        panel_y=margin,
        panel_w=panel_w,
        panel_h=board_px,
        window=(width, height),
        margin=margin,
    )
