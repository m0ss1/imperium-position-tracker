"""CSV position logging for tracking sessions.

Appends timestamped player and entity position records to a CSV file
readable in spreadsheet software.
"""
import csv
from datetime import datetime

CSV_HEADER = ["timestamp", "source", "slot", "name", "x", "y", "distance", "kind", "detail"]
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S.%f"


class PositionCsvLogger:
    """Append position records to a CSV file, one row per sample."""

    def __init__(self, path: str, now_fn=datetime.now):
        self._now_fn = now_fn
        self._file = open(path, "a", newline="", encoding="utf-8")
        # In append mode tell() is the end-of-file offset, so this check is
        # atomic with the open (no exists/getsize race).
        needs_header = self._file.tell() == 0
        self._writer = csv.writer(self._file)
        if needs_header:
            self._writer.writerow(CSV_HEADER)
            self._file.flush()

    def __enter__(self) -> "PositionCsvLogger":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()

    def _timestamp(self) -> str:
        # %f gives microseconds (6 digits); drop the last 3 for milliseconds.
        return self._now_fn().strftime(TIMESTAMP_FORMAT)[:-3]

    def log_player(self, x: int, y: int) -> None:
        """Write one local player position row."""
        self._writer.writerow([self._timestamp(), "player", "", "", x, y, "", "", ""])
        self._file.flush()

    def log_entity(
        self,
        slot: int,
        name: str,
        x: int,
        y: int,
        distance: int,
        kind: int,
        detail: int,
    ) -> None:
        """Write one entity slot position row."""
        self._writer.writerow(
            [self._timestamp(), "entity", slot, name, x, y, distance, kind, detail]
        )
        self._file.flush()

    def close(self) -> None:
        if not self._file.closed:
            self._file.close()
