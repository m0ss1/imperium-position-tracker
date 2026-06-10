# Requirements: Imperium Position Tracker

**Defined:** 2025-01-29
**Core Value:** Accurate, real-time X/Y position tracking for all visible entities in the game

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Memory Reading

- [x] **MEM-01**: Attach to running Imperium AO/Classic process
- [x] **MEM-02**: Read integer values from memory addresses
- [x] **MEM-03**: Handle process permissions (OpenProcess with proper flags)
- [x] **MEM-04**: Graceful error handling when game closes or isn't running

### Entity Tracking

- [x] **ENT-01**: Read player character's X coordinate in real-time
- [x] **ENT-02**: Read player character's Y coordinate in real-time
- [ ] **ENT-03**: Read other visible players' X coordinates
- [ ] **ENT-04**: Read other visible players' Y coordinates
- [x] **ENT-05**: Update positions continuously (10-30 Hz refresh)

### Display

- [ ] **DSP-01**: Window showing player's live X/Y coordinates
- [ ] **DSP-02**: Window showing other players' positions

### Data Export

- [ ] **EXP-01**: Export position data to CSV file
- [ ] **EXP-02**: Include timestamps with each position record

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Advanced Memory

- **MEM-05**: Pattern/signature scanning (auto-find addresses)
- **MEM-06**: Pointer chain resolution
- **MEM-07**: Auto-reconnect when game restarts

### Extended Tracking

- **ENT-06**: Track NPC positions (monsters, vendors) - initial continuous nearby tracking implemented
- **ENT-07**: Calculate distances between entities
- **ENT-08**: Movement history/coordinate trails

### Advanced Display

- **DSP-03**: Entity list with all tracked positions
- **DSP-04**: Visual minimap/radar overlay
- **DSP-05**: Color-coded entity types

### Advanced Export

- **EXP-03**: JSON structured logging
- **EXP-04**: Session replay from logs

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Memory writing | Read-only tool, no game modification |
| Automation/botting | Observation only, no automated gameplay |
| Network packet capture | Memory reading is more precise for real-time |
| Anti-cheat bypass development | Not building cheat tools, just observation |
| Kernel-level operations | User-mode only, safer and simpler |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| MEM-01 | Phase 1 | Complete |
| MEM-02 | Phase 1 | Complete |
| MEM-03 | Phase 1 | Complete |
| MEM-04 | Phase 1 | Complete |
| ENT-01 | Phase 2 | Complete |
| ENT-02 | Phase 2 | Complete |
| ENT-03 | Phase 3 | Pending |
| ENT-04 | Phase 3 | Pending |
| ENT-05 | Phase 2 | Complete |
| DSP-01 | Phase 5 | Pending |
| DSP-02 | Phase 5 | Pending |
| EXP-01 | Phase 4 | Pending |
| EXP-02 | Phase 4 | Pending |

**Coverage:**
- v1 requirements: 13 total
- Mapped to phases: 13
- Unmapped: 0

---
*Requirements defined: 2025-01-29*
*Last updated: 2026-05-23 after CoverAO entity tracking*
