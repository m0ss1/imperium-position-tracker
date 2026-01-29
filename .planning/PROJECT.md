# Imperium Position Tracker

## What This Is

A Python tool that reads memory from the running Imperium AO/Classic game client to extract and display real-time X/Y positions for the player, other players, and NPCs. The extracted position data will inform the development of Imperium Open Source by revealing spawn points, movement patterns, and map layouts.

## Core Value

Accurate, real-time X/Y position tracking for all visible entities in the game.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Read player's own X/Y position from game memory in real-time
- [ ] Read other visible players' X/Y positions
- [ ] Read visible NPCs' X/Y positions
- [ ] Continuously update positions (real-time refresh)
- [ ] Display visual map/grid overlay showing entity positions
- [ ] Log position data to file for later analysis
- [ ] Document discovered memory addresses and offsets

### Out of Scope

- Network packet capture — memory reading is more precise for real-time data
- Modifying game memory — read-only tool, no cheating functionality
- Server-side data — only reading what the client knows
- Game automation — this is purely an observation/extraction tool

## Context

**Target Game:** Imperium AO/Classic (based on Argentum Online)
- Tile-based MMORPG with DirectX 8 graphics
- Game UI shows X/Y coordinates (makes address discovery easier)
- Compiled binary client (no source code access)
- Custom binary network protocol (Argentum Online derivative)

**Purpose:** Extract position data to understand game mechanics for Imperium Open Source development:
- NPC spawn locations and patrol patterns
- Map boundaries and structure
- Player movement mechanics
- Entity density and distribution

**User Context:**
- No prior experience with memory inspection tools
- Can run the game client
- Needs guided process for memory address discovery

## Constraints

- **Tech Stack**: Python — user preference, good library ecosystem for memory reading
- **Method**: Memory reading — more precise and real-time than network capture
- **Platform**: Windows — game client is Windows-only
- **Access**: Read-only — no memory modification, purely observational

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Memory reading over packet capture | More precise, real-time, no latency issues | — Pending |
| Python as implementation language | User familiarity, good libraries (pymem) | — Pending |
| Cheat Engine for address discovery | Standard tool, well-documented, free | — Pending |
| CE Nameless plugin for anti-detection | User found: github.com/dovezp/ce.plugin.nameless | — Pending |

---
*Last updated: 2025-01-29 after requirements definition*
