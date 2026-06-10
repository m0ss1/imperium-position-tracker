---
phase: 02-player-position-tracking
plan: 03
subsystem: integration-verification
tags: [coverao, ce-bridge, verification, coordinates, preset]

# Dependency graph
requires:
  - phase: 02-02
    provides: Real-time coordinate display and CLI tracking mode
  - external: Cheat Engine MCP bridge loaded and attached
provides:
  - Verified CoverAO.exe player coordinate tracking
  - CoverAO preset for track_position_ce.py
  - Confirmed module-relative X/Y offsets
affects: [03-multi-entity-tracking, data-export, visual-display]

# Tech tracking
tech-stack:
  added:
    - pywin32
  patterns:
    - CE bridge named pipe read-only tracking
    - Preset-based target configuration
    - Module-relative coordinate offsets

key-files:
  created:
    - tests/test_track_position_ce.py
  modified:
    - track_position_ce.py
    - requirements.txt

key-decisions:
  - "Use CoverAO.exe as the active target for current development."
  - "Use Cheat Engine MCP bridge for tracking to avoid requiring administrator access from pymem."
  - "Store CoverAO coordinates as module-relative address expressions: CoverAO.exe+54FC68 and CoverAO.exe+54FC6C."
  - "Keep ImperiumClassic.exe as an alternate preset for prior discovered addresses."

# Metrics
duration: live verification session
completed: 2026-05-23
---

# Phase 2 Plan 03: CoverAO Integration Verification Summary

**CoverAO player position tracking verified through the Cheat Engine MCP bridge and added as a tracker preset.**

## Accomplishments

- Confirmed `CoverAO.exe` was running and CE could attach through the MCP bridge.
- Verified the bridge responded with `CE MCP Bridge v12.0.0 alive`.
- Discovered and verified player coordinate addresses using exact-value scans and movement filters.
- Added a `coverao` preset to `track_position_ce.py`.
- Added CLI configuration for presets, address overrides, process overrides, and refresh rate.
- Added unit tests for the CoverAO preset and config override behavior.
- Added `pywin32` to project requirements because the CE bridge tracker uses Windows named pipes.

## Verified Addresses

Active target:

- Process: `CoverAO.exe`
- Module base during verification: `0x00400000`
- X absolute address during session: `0x0094FC68`
- Y absolute address during session: `0x0094FC6C`
- X module-relative expression: `CoverAO.exe+54FC68`
- Y module-relative expression: `CoverAO.exe+54FC6C`
- Value type: `dword`

Verification movement sequence:

- `59,64`
- `60,64`
- `60,63`
- `59,63`

The selected pair followed all movement checks. Two heap mirrors also followed the values (`0x028DA664/+4`, `0x039390C8/+4`), but the module-relative pair is preferred because it is more likely to survive session restarts.

## Verification Commands

```powershell
python -m unittest tests.test_track_position_ce
python -m compileall src track_position_ce.py tests
```

Live read verification:

```text
attach= {'success': True, 'process_id': 3336, 'process_name': 'CoverAO.exe'}
position= (59, 63)
```

## Usage

```powershell
python track_position_ce.py --preset coverao
```

Optional overrides:

```powershell
python track_position_ce.py --preset coverao --x-address CoverAO.exe+54FC68 --y-address CoverAO.exe+54FC6C --hz 10
```

## Next Phase Readiness

Phase 2 success criteria are satisfied for the active target:

- Player X coordinate reads in real time.
- Player Y coordinate reads in real time.
- The tracker updates continuously through the CE bridge loop.
- Read values matched the game client's visible coordinates during movement checks.

Next recommended work: Phase 3, multi-entity tracking. Start by discovering nearby visible player/NPC coordinate structures relative to the verified player coordinate pair.
