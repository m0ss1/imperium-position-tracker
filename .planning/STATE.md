# Project State

## Project Reference

See: .planning/PROJECT.md

**Core value:** Accurate, real-time X/Y position tracking for all visible entities in the game.
**Current focus:** Phase 4: Data Export (Phase 3 plan 03-03 pending live conditions).

## Current Position

Phase: 4 of 5 (Data Export), started while 03-03 awaits live validation
Plan: 1 of TBD in current phase
Status: In progress
Last activity: 2026-06-10 - Added CSV position logging via --csv flag (TDD, 18 tests green) and live-validated it against running CoverAO

Progress: Phases 1-2 complete; Phase 3 has discovery plus continuous tracking
(03-03 visible-player validation blocked until another player is on screen);
Phase 4 CSV logging implemented and live-validated (player + entity rows).

## Performance Metrics

**Velocity:**
- Total plans completed: 7
- Phase 1: 3/3 complete
- Phase 2: 3/3 complete
- Phase 3: 2/TBD complete
- Phase 4: 1/TBD complete

**By Phase:**

| Phase | Plans | Status |
|-------|-------|--------|
| 01-core-memory-reading | 3/3 | Complete |
| 02-player-position-tracking | 3/3 | Complete |
| 03-multi-entity-tracking | 2/TBD | In progress (03-03 blocked on live conditions) |
| 04-data-export | 1/TBD | In progress |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.

Recent decisions affecting current work:

- Memory reading over packet capture (more precise, real-time).
- Python as implementation language (user familiarity, good libraries).
- Cheat Engine for address discovery (standard tool, well-documented).
- Cheat Engine MCP bridge for live tracking without requiring the Python process to open the game directly as admin.

**Phase 1 Execution Decisions:**

- Custom exception hierarchy for user-friendly error messages (01-01).
- Properties for `is_attached` / `process_id` over methods (01-01).
- Explicit `detach()` method for graceful resource cleanup (01-01).
- `MemoryReader` accepts `ProcessManager` via dependency injection (01-02).
- Process health check before every read operation (01-02).
- CLI uses exit codes 0-4 for specific error types (01-02).
- Verify with real game before Phase 2 - caught process name mismatch (01-03).

**Critical Discoveries:**

- Actual original Imperium Classic process name is `ImperiumClassic.exe`, not `ImperiumAO.exe`.
- Active target changed to `CoverAO.exe` on 2026-05-23.
- CoverAO is a 32-bit VB6/DirectX8 client under WOW64.
- CoverAO player coordinates were verified as `dword` values:
  - X: `CoverAO.exe+54FC68`
  - Y: `CoverAO.exe+54FC6C`
  - Y is stored at X+4 for the selected module-relative pair.
- Two heap mirror pairs also tracked movement during discovery:
  - `0x028DA664` / `0x028DA668`
  - `0x039390C8` / `0x039390CC`
  The module-relative pair is preferred for restart stability.
- CoverAO entity/NPC discovery found a candidate table using read-only CE Lua scanning:
  - Candidate stride: `0x5B0`
  - Observed current-session table area: `0x03646638` through `0x036482A8`
  - Nearby NPCs left/right of player at `(59,65)` matched slots:
    - `0x03647CF8` = `(58,65)`
    - `0x036482A8` = `(60,65)`
  - The table is heap-based; the chosen anchor may shift between active slots and must be rediscovered each run instead of hardcoded.
- Continuous nearby entity tracking was verified with `--track-entities` logic:
  - Discovery returned `0x03645AD8` with stride `0x5B0` during the latest live run.
  - Three consecutive frames at player `(59,65)` included:
    - slot `6` = `(58,65)`, distance `1`, kind `3`, detail `30`
    - slot `7` = `(60,65)`, distance `1`, kind `3`, detail `32`
  - Output filters by Chebyshev tile radius (`max(abs(dx), abs(dy))`).
- CoverAO entity name discovery:
  - Search for `Lobo` found many static/resource strings, but live entity slots did not store the name directly.
  - Live movement sampling showed nearby moving entities with `detail=14`.
  - `kind` can alternate between `3` and `4`, so the current label should depend on `detail=14`, not `kind`.
  - `detail=14` is now displayed as `Lobo` in the tracker.

**Phase 2 Execution Decisions:**

- Support both adjacent (Y=X+4) and separate pointer chains via optional `y_offsets` (02-01).
- Empty offsets return `base_address`; single offset adds without dereferencing (02-01).
- Validate `MemoryReader` attachment in `CoordinateReader` constructor (02-01).
- Use carriage return display pattern for flicker-free real-time output (02-02).
- Fixed-width format strings ensure clean overwriting of previous output (02-02).
- Hz validation in constructor prevents CPU waste (02-02).
- `track_position_ce.py` now supports presets (02-03).
- `track_position_ce.py --preset coverao` reads live CoverAO coordinates through CE MCP bridge (02-03).
- `--preset imperiumclassic` preserves the prior ImperiumClassic.exe address discovery (02-03).

**Phase 4 Execution Decisions:**

- CSV logging lives in a separate root module `csv_logger.py` to keep `track_position_ce.py` under the 800-line limit (04-01).
- Unified CSV schema `timestamp,source,slot,name,x,y,distance,kind,detail` covers both player-only and entity tracking modes (04-01).
- Timestamps use `YYYY-MM-DD HH:MM:SS.mmm` with an injected clock for tests (04-01).
- Header written only when the file is empty (checked via `tell()` after append-mode open); every row flushed immediately (04-01).
- Failed bridge reads (`???`) are never written to the CSV (04-01).
- Entity frames without a local player position are skipped, since the distance column cannot be computed (04-01).
- CSV output live-validated against CoverAO PID 18284: player-only mode logged 48 rows in 5s; entity mode logged 1172 rows (123 player + 1049 entity, 136 Lobo) in 25s (04-01).
- `--track-entities` spends the first several seconds on discovery before logging starts; short sessions may only contain the header (04-01).
- Runtime `.csv` session logs are gitignored (04-01).

### Pending Todos

- Re-verify the entity table discovery after restarting CoverAO.
- Determine how to represent multiple entities in memory and output.
- Add more `detail -> name` mappings as they are visually confirmed.
- Validate whether player entities share the same slot layout when other users are online.

### Blockers/Concerns

- Coordinate addresses may change after a game update. Re-verify the module-relative CoverAO pair after restarting the client.
- Multi-entity tracking needs a repeatable discovery method. The next phase should avoid hardcoding one-off heap mirrors until their structure is understood.
- Current entity slot addresses are heap addresses and likely session-specific.
- Keep the tool read-only. Do not add memory writing or gameplay automation.

## Session Continuity

Last session: 2026-06-10
Stopped at: Implemented and live-validated CSV position logging (`--csv`) against running CoverAO; committed pending Phase 3 work.
Resume file: `.planning/phases/04-data-export/04-01-SUMMARY.md`
Next: Resume 03-03 (visible players / entity kind classification) when another player is on screen; or plan Phase 5 (visual display).

Live environment note: CE 7.5 launcher fails because antivirus removed `cheatengine-x86_64-SSE4-AVX2.exe`. Workaround: launch `cheatengine-x86_64.exe` directly (elevated) — the `autorun/mcp_bridge_autoload.lua` then starts the bridge on `\\.\pipe\CE_MCP_Bridge_v99`. The tracker uses the bridge repo venv at `cheatengine-mcp-bridge\.venv` for pywin32.
