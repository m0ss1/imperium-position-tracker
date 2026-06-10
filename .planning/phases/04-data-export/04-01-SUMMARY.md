# Phase 4 Plan 01 Summary: CSV Position Logging

## Goal

Append timestamped position records to a CSV file during tracking sessions
(requirements EXP-01, EXP-02).

## Result

Both tracking modes can now log to CSV:

```powershell
# Player position only
python track_position_ce.py --preset coverao --csv session.csv

# Player + nearby entities
python track_position_ce.py --preset coverao --track-entities --radius 18 --csv session.csv
```

## Implementation

- New module `csv_logger.py` with `PositionCsvLogger` (kept out of
  `track_position_ce.py` to respect the 800-line file limit).
- Unified schema for both modes:
  `timestamp,source,slot,name,x,y,distance,kind,detail`
  - Player rows use `source=player` and leave entity columns empty.
  - Entity rows carry slot index, resolved name (e.g. `Lobo` for
    `detail=14`), position, tile distance, `kind`, and `detail`.
- Timestamps are `YYYY-MM-DD HH:MM:SS.mmm` (Excel/Sheets friendly). The
  clock is injected via `now_fn` for deterministic tests.
- File opens in append mode; the header is written only when the file is
  new or empty, so restarting a session appends cleanly.
- Every row is flushed immediately so a crash mid-session loses nothing.
- Failed bridge reads (`???`) are skipped via `log_player_sample`, never
  written to the CSV.
- Entity tracking frames log through `log_tracking_frame`: one player row
  plus one row per nearby slot, computing tile distance when missing.

## Tests

TDD (RED → GREEN), 18 total passing:

- Header creation and player row format with fixed clock.
- Entity row carries all fields.
- Reopening appends without duplicating the header.
- Rows are flushed immediately (readable before close).
- `--csv` parsing and `None` default.
- `log_player_sample` skips failed reads.
- `log_tracking_frame` writes player plus entity rows and skips frames
  without a local position.

## Not Verified Live

The game/CE bridge was not running this session. Pending live check:
run a tracking session with `--csv` and open the result in a spreadsheet.

## Next Step

Live-validate CSV output during a real CoverAO session, then plan 04-02
(if needed) or return to 03-03 visible-player validation when another
player is available.
