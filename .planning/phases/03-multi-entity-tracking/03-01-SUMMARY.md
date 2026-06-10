# Phase 3 Plan 01 Summary: CoverAO Entity Slot Discovery

## Goal

Find a repeatable, read-only way to discover visible entity/NPC coordinate slots in CoverAO memory.

## Result

Implemented a one-shot discovery mode in `track_position_ce.py`:

```powershell
python track_position_ce.py --preset coverao --discover-entities
```

The scan runs through the Cheat Engine MCP bridge and executes read-only Lua inside Cheat Engine. It does not write game memory.

## Live Verification

Context:

- Local player visible coordinate: `(59,65)`
- Two NPCs visible immediately left and right of the player

Confirmed output:

- Local player: `(59,65)` from `CoverAO.exe+54FC68` / `CoverAO.exe+54FC6C`
- Observed candidate entity table area in current session: `0x03646638` through `0x036482A8`
- Candidate slot stride: `0x5B0`
- NPC-like slots:
  - `0x03647CF8` = `(58,65)`
  - `0x036482A8` = `(60,65)`

Additional active slots with the same structure were found around the same table, including `(49,65)`, `(50,65)`, `(51,65)`, `(52,65)`, `(48,68)`, `(74,66)`, and others.

## Implementation Notes

- Added `EntitySlot` and `EntityScanResult` dataclasses.
- Added parser and formatter for tab-separated CE Lua scan output.
- Added CLI flags:
  - `--discover-entities`
  - `--entity-radius`
  - `--entity-limit`
- The Lua scan:
  - Reads local player X/Y as the scan anchor.
  - Scans readable/writable committed memory.
  - Looks for adjacent dword X/Y pairs near the local player.
  - Filters slots with marker `0x01000000` and kind `3` or `4`.
  - Scores candidates by neighboring active slots at stride `0x5B0`.

## Verification Commands

```powershell
python -m unittest discover -s tests -p "test*.py"
python -m compileall src track_position_ce.py tests
python track_position_ce.py --preset coverao --discover-entities --entity-radius 30 --entity-limit 80
```

All automated tests passed, compile verification passed, and repeated live CoverAO scans found the two expected NPC-adjacent coordinates. The exact anchor selected by scoring can change between active slots, so the table must be rediscovered instead of hardcoded.

## Follow-up

Completed in `03-02-SUMMARY.md`: continuous nearby entity tracking now rediscovers the table at startup, reads active slots at 10-30 Hz, and prints local player plus nearby entity slots.
