"""Геометрия окна без Pygame."""

import unittest

from game.layout import compute_layout


class LayoutTest(unittest.TestCase):
    def test_grid_fits_the_board_square(self):
        layout = compute_layout(18, 18)
        self.assertGreaterEqual(layout.board_px, layout.cell * 18)
        self.assertEqual(layout.cell_top_left(0, 0), (layout.board_x, layout.board_y))
        right, bottom = layout.cell_top_left(17, 17)
        self.assertLess(right + layout.cell, layout.board_x + layout.board_px)
        self.assertLess(bottom + layout.cell, layout.board_y + layout.board_px)

    def test_window_has_room_for_the_panel(self):
        layout = compute_layout(14, 14)
        self.assertGreater(layout.window[0], layout.panel_x + layout.panel_w - 1)
        self.assertEqual(layout.window[1], layout.margin * 2 + layout.board_px)

    def test_tiny_cell_is_rejected(self):
        with self.assertRaises(ValueError):
            compute_layout(200, 200, board_px=100)


if __name__ == "__main__":
    unittest.main()
