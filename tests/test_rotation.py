import tempfile
import unittest
from pathlib import Path
from sys import path

path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from rotate_activity import rotate


class RotationTests(unittest.TestCase):
    def test_creates_ten_then_rotates_to_one(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            activity = root / "activity"
            activity.mkdir()
            (activity / "keep-me.txt").write_text("unrelated")
            for number in range(1, 11):
                self.assertEqual(rotate(root), number)
                self.assertTrue((activity / f"file{number}.txt").exists())
            self.assertEqual(rotate(root), 1)
            self.assertTrue((activity / "file1.txt").exists())
            for number in range(2, 11):
                self.assertFalse((activity / f"file{number}.txt").exists())
            self.assertEqual((activity / "counter.txt").read_text().strip(), "1")
            self.assertTrue((activity / "keep-me.txt").exists())

    def test_rejects_invalid_counter_without_deleting(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            activity = root / "activity"
            activity.mkdir()
            (activity / "counter.txt").write_text("../../oops")
            (activity / "file1.txt").write_text("original")
            with self.assertRaises(ValueError):
                rotate(root)
            self.assertEqual((activity / "file1.txt").read_text(), "original")


if __name__ == "__main__":
    unittest.main()
