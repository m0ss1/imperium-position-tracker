import csv
from datetime import datetime
from pathlib import Path
import tempfile
import unittest

from csv_logger import PositionCsvLogger


FIXED_NOW = datetime(2026, 6, 10, 14, 30, 5, 123456)


def fixed_clock():
    return FIXED_NOW


class PositionCsvLoggerTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.csv_path = Path(self._tmpdir.name) / "positions.csv"

    def read_rows(self):
        with open(self.csv_path, newline="", encoding="utf-8") as f:
            return list(csv.reader(f))

    def test_creates_file_with_header_and_player_row(self):
        logger = PositionCsvLogger(str(self.csv_path), now_fn=fixed_clock)
        logger.log_player(59, 65)
        logger.close()

        rows = self.read_rows()
        self.assertEqual(
            rows[0],
            ["timestamp", "source", "slot", "name", "x", "y", "distance", "kind", "detail"],
        )
        self.assertEqual(
            rows[1],
            ["2026-06-10 14:30:05.123", "player", "", "", "59", "65", "", "", ""],
        )

    def test_writes_entity_row_with_all_fields(self):
        logger = PositionCsvLogger(str(self.csv_path), now_fn=fixed_clock)
        logger.log_entity(slot=7, name="Lobo", x=60, y=65, distance=1, kind=3, detail=14)
        logger.close()

        rows = self.read_rows()
        self.assertEqual(
            rows[1],
            ["2026-06-10 14:30:05.123", "entity", "7", "Lobo", "60", "65", "1", "3", "14"],
        )

    def test_reopening_appends_without_duplicate_header(self):
        logger = PositionCsvLogger(str(self.csv_path), now_fn=fixed_clock)
        logger.log_player(59, 65)
        logger.close()

        logger = PositionCsvLogger(str(self.csv_path), now_fn=fixed_clock)
        logger.log_player(60, 65)
        logger.close()

        rows = self.read_rows()
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0][0], "timestamp")
        self.assertEqual(rows[1][4:6], ["59", "65"])
        self.assertEqual(rows[2][4:6], ["60", "65"])

    def test_rows_are_flushed_immediately(self):
        logger = PositionCsvLogger(str(self.csv_path), now_fn=fixed_clock)
        logger.log_player(59, 65)
        self.addCleanup(logger.close)

        rows = self.read_rows()
        self.assertEqual(len(rows), 2)


if __name__ == "__main__":
    unittest.main()
