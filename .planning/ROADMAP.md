# Roadmap: Imperium Position Tracker

## Overview

This roadmap delivers a Python memory reading tool that extracts real-time X/Y positions from the Imperium AO/Classic game client. The journey starts with foundational memory access, progresses through player and multi-entity tracking, adds data persistence via CSV export, and culminates in a visual display showing live position data.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Core Memory Reading** - Establish process attachment and basic memory operations
- [x] **Phase 2: Player Position Tracking** - Extract and update player X/Y coordinates in real-time
- [ ] **Phase 3: Multi-Entity Tracking** - Extend tracking to other visible players
- [ ] **Phase 4: Data Export** - Log position data to CSV files with timestamps
- [ ] **Phase 5: Visual Display** - Create windows showing live position data

## Phase Details

### Phase 1: Core Memory Reading
**Goal**: Tool can attach to running game process and read integer values from memory addresses
**Depends on**: Nothing (first phase)
**Requirements**: MEM-01, MEM-02, MEM-03, MEM-04
**Success Criteria** (what must be TRUE):
  1. Tool successfully attaches to Imperium AO/Classic process by name
  2. Tool reads integer values from specified memory addresses without crashing
  3. Tool handles proper process permissions (OpenProcess with PROCESS_VM_READ)
  4. Tool displays clear error message when game is not running or closes during operation
**Plans**: 3 plans

Plans:
- [x] 01-01-PLAN.md - Project setup and ProcessManager implementation
- [x] 01-02-PLAN.md - MemoryReader and CLI entry point
- [x] 01-03-PLAN.md - Human verification with actual game

### Phase 2: Player Position Tracking
**Goal**: Tool continuously reads and displays player character's X/Y coordinates in real-time
**Depends on**: Phase 1
**Requirements**: ENT-01, ENT-02, ENT-05
**Success Criteria** (what must be TRUE):
  1. Console displays player's current X coordinate updating in real-time
  2. Console displays player's current Y coordinate updating in real-time
  3. Position updates occur continuously at 10-30 Hz refresh rate
  4. Tool shows accurate coordinates matching game client's displayed values
**Plans**: 3 plans

Plans:
- [x] 02-01-SUMMARY.md - Memory reader extensions and CoordinateReader
- [x] 02-02-SUMMARY.md - Real-time position display and CLI tracking mode
- [x] 02-03-SUMMARY.md - CoverAO integration verification and CE bridge preset

### Phase 3: Multi-Entity Tracking
**Goal**: Tool tracks positions for both player and other visible players simultaneously
**Depends on**: Phase 2
**Requirements**: ENT-03, ENT-04
**Success Criteria** (what must be TRUE):
  1. Console displays X coordinates for other visible players in real-time
  2. Console displays Y coordinates for other visible players in real-time
  3. Tool distinguishes between player's own position and other players' positions
  4. Multi-entity tracking maintains same 10-30 Hz refresh rate as single player
**Plans**: 2+ plans

Plans:
- [x] 03-01-SUMMARY.md - CoverAO entity/NPC slot discovery scan
- [x] 03-02-SUMMARY.md - Continuous nearby entity tracker
- [ ] 03-03-PLAN.md - Validate visible players and classify entity kinds

### Phase 4: Data Export
**Goal**: Position data is saved to CSV file with timestamps for later analysis
**Depends on**: Phase 3
**Requirements**: EXP-01, EXP-02
**Success Criteria** (what must be TRUE):
  1. CSV file is created and contains position records from current session
  2. Each position record includes timestamp showing when it was captured
  3. CSV file is readable in spreadsheet software (Excel, Google Sheets)
  4. Position data continues logging throughout entire game session without file corruption
**Plans**: 1+ plans

Plans:
- [x] 04-01-SUMMARY.md - CSV position logging via --csv flag (pending live validation)

### Phase 5: Visual Display
**Goal**: User has dedicated windows showing live position data in organized format
**Depends on**: Phase 4
**Requirements**: DSP-01, DSP-02
**Success Criteria** (what must be TRUE):
  1. Window displays player's live X/Y coordinates in readable format
  2. Window displays other players' positions in list or grid format
  3. Display updates in real-time reflecting current game state
  4. Windows remain responsive and don't freeze during operation
**Plans**: TBD

Plans:
- [ ] TBD during plan-phase

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Core Memory Reading | 3/3 | Complete | 2026-01-29 |
| 2. Player Position Tracking | 3/3 | Complete | 2026-05-23 |
| 3. Multi-Entity Tracking | 2/TBD | In progress (03-03 blocked on live conditions) | - |
| 4. Data Export | 1/TBD | In progress | - |
| 5. Visual Display | 0/TBD | Not started | - |
