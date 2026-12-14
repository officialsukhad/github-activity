import unittest
from datetime import datetime
from pathlib import Path
from sys import path

path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from commit_email import indian_time


class EmailNotificationTests(unittest.TestCase):
    def test_commit_timestamp_converted_to_ist(self):
        self.assertEqual(indian_time("2026-12-14T15:00:00+00:00"),
                         "14 Dec 2026, 08:30:00 PM IST")

    def test_utc_offset_conversion(self):
        self.assertEqual(indian_time("2026-12-14T16:00:00+01:00"),
                         "14 Dec 2026, 08:30:00 PM IST")


if __name__ == "__main__":
    unittest.main()
