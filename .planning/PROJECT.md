# Imperium Position Tracker

## What This Is

A Python tool that reads memory from a running Argentum/Imperium-style game client to extract and display real-time X/Y positions for the player, other players, and NPCs. The extracted position data will inform the development of Imperium Open Source by revealing spawn points, movement patterns, and map layouts.

## Core Value

Accurate, real-time X/Y position tracking for all visible entities in the game.

## Requirements

### Validated

- [x] Read player's own X/Y position from `CoverAO.exe` in real time through the Cheat Engine MCP bridge.
- [x] Continuously update player position display through `track_position_ce.py --preset coverao`.
- [x] Document discovered CoverAO player coordinate offsets.
- [x] Discover CoverAO entity/NPC-like coordinate slots near the local player with a read-only CE bridge scan.
- [x] Track nearby CoverAO entity/NPC slots continuously after discovery.

### Active

- [ ] Read other visible players' X/Y positions.
- [ ] Validate whether visible players use the same entity slot layout as NPCs.
- [ ] Display visual map/grid overlay showing entity positions.
- [ ] Log position data to file for later analysis.

### Out of Scope

- Network packet capture - memory reading is more precise for real-time data.
- Modifying game memory - read-only tool, no cheating functionality.
- Server-side data - only reading what the client knows.
- Game automation - this is purely an observation/extraction tool.

## Context

**Target Game:** CoverAO / Imperium AO / Imperium Classic family (based on Argentum Online)

- Tile-based MMORPG with DirectX 8 graphics.
- Game UI shows X/Y coordinates, which makes address discovery easier.
- Compiled Windows client.
- CoverAO is a 32-bit VB6/DirectX8 client under WOW64.

**Purpose:** Extract position data to understand game mechanics for Imperium Open Source development:

- NPC spawn locations and patrol patterns.
- Map boundaries and structure.
- Player movement mechanics.
- Entity density and distribution.

**User Context:**

- Can run the game client and provide visible coordinates.
- Needs a guided process for memory address discovery.
- Wants the tracker to support CoverAO now, while preserving prior ImperiumClassic discoveries.

## Constraints

- **Tech Stack:** Python.
- **Method:** Read-only memory reading through Cheat Engine MCP bridge and/or direct `pymem`.
- **Platform:** Windows.
- **Access:** Read-only. No memory modification, no automation.

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Memory reading over packet capture | More precise, real-time, no latency issues | Accepted |
| Python as implementation language | User familiarity, good libraries (`pymem`, `pywin32`) | Accepted |
| Cheat Engine for address discovery | Standard tool, well-documented, already compiled locally | Accepted |
| Cheat Engine MCP bridge for live tracking | Avoids direct admin-only process access from Python; supports CE address expressions | Implemented |
| CoverAO as active target | User is currently logged in to `CoverAO.exe` | Active |
| CoverAO player coordinate preset | Verified by movement sequence `59,64 -> 60,64 -> 60,63 -> 59,63` | `CoverAO.exe+54FC68`, `CoverAO.exe+54FC6C` |
| Preserve ImperiumClassic preset | Prior discovered addresses may still be useful | `--preset imperiumclassic` |
| CoverAO entity discovery | NPCs left/right of player at `(59,65)` matched slots `(58,65)` and `(60,65)` | Candidate table stride `0x5B0`, detected by `--discover-entities` |
| CoverAO entity tracking | Full memory scan is too expensive for each frame | Use discovery once, then read `0x5B0` slots continuously with `--track-entities` |
| CoverAO Lobo label | Moving nearby entities with `detail=14` matched the visible wolf behavior | Display `detail=14` as `Lobo`; `kind` may alternate between `3` and `4` |

---
*Last updated: 2026-05-23 after CoverAO entity tracking*
