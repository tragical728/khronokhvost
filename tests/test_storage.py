"""JSON с результатами партий."""

import tempfile
import unittest
from pathlib import Path

from game.storage import StorageError, append_result, best_for_player, load_results


class StorageTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "nested" / "results.json"

    def tearDown(self):
        self.directory.cleanup()

    def test_append_creates_a_list_and_keeps_old_rows(self):
        append_result(self.path, {"player": "Alex", "score": 10})
        append_result(self.path, {"player": "Mira", "score": 30})
        rows = load_results(self.path)
        self.assertEqual([row["player"] for row in rows], ["Alex", "Mira"])
        self.assertIn("Alex", self.path.read_text(encoding="utf-8"))

    def test_russian_name_stays_readable(self):
        append_result(self.path, {"player": "Данил", "score": 20})
        self.assertIn("Данил", self.path.read_text(encoding="utf-8"))

    def test_best_score_is_per_player(self):
        append_result(self.path, {"player": "Alex", "score": 10})
        append_result(self.path, {"player": "Alex", "score": 40})
        append_result(self.path, {"player": "Mira", "score": 90})
        self.assertEqual(best_for_player(self.path, "Alex"), 40)
        self.assertIsNone(best_for_player(self.path, "Никто"))

    def test_missing_file_is_an_empty_list(self):
        self.assertEqual(load_results(self.path), [])

    def test_broken_json_raises_and_is_left_alone(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{", encoding="utf-8")
        with self.assertRaises(StorageError):
            append_result(self.path, {"player": "Alex"})
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{")

    def test_json_object_instead_of_list_is_rejected(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{}", encoding="utf-8")
        with self.assertRaises(StorageError):
            load_results(self.path)


if __name__ == "__main__":
    unittest.main()
