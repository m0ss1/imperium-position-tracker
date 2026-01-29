# Project Research Summary

**Project:** Python Memory Reader for Imperium AO/Classic
**Domain:** Game Memory Reading and Position Tracking Tools
**Researched:** 2026-01-29
**Confidence:** MEDIUM

## Executive Summary

Game memory readers for position tracking are built using a Producer-Consumer architecture where external memory reading (via Windows API) runs in separate threads from visualization and logging. The recommended approach for Imperium AO/Classic is to use Pymem for memory access, NumPy for fast pattern scanning, and Dear PyGui for GPU-accelerated overlays. The architecture separates memory reading (producer) from entity management (domain model) and consumers (logger, display), connected via thread-safe queues.

The critical path starts with proving feasibility through basic memory reading, then building entity management, followed by logging and display consumers. Pattern scanning (not hardcoded addresses) must be implemented from day one to survive game updates. The major technical risk is hardcoded memory addresses causing tool breakage after patches; the major project risk is anti-cheat detection, which MUST be researched with the Imperium AO community before any development begins.

For Imperium AO/Classic specifically, this is likely an older 32-bit game without sophisticated anti-cheat, but community verification is required. The tool should stay strictly read-only, poll at modest rates (10-30 Hz), and use external memory access only (no DLL injection). This positions the tool as an analysis aid rather than a competitive cheat.

## Key Findings

### Recommended Stack

Python 3.10-3.12 with Pymem 1.14.0 provides actively maintained memory manipulation (Oct 2024 release, 360 GitHub stars, active Discord). NumPy 2.3+ enables vectorized pattern scanning with 162x speedup over pure Python. Dear PyGui offers GPU-accelerated GUI at 90 FPS vs 20 FPS for Tkinter, though transparent clickthrough overlays aren't officially supported yet (fallback to overlayGUI or PyOpenGL if needed). Structlog 25.5.0 provides modern structured logging with JSON output for machine-readable position data.

**Core technologies:**
- **Pymem 1.14.0**: Process memory read/write — most actively maintained Python memory library, clean API, native Windows support for 32/64-bit
- **NumPy 2.3+**: Fast byte pattern scanning — vectorized operations essential for scanning large memory regions efficiently
- **Dear PyGui (latest)**: Visual overlay and data display — GPU-accelerated, 90 FPS performance, modern immediate-mode paradigm ideal for real-time updates
- **structlog 25.5.0**: Structured logging — fast JSON output, released Oct 2025, ideal for timestamped position data
- **Python 3.10-3.12**: Runtime — 3.12 offers best performance, needed for modern type hints

**Critical version requirements:**
- Python >=3.8, <4.0 (Pymem requirement)
- NumPy 2.x series (current as of mid-2025)
- Use `pymem[speed]` for optional performance improvements

**Phase 1 MVP stack (defer GUI):**
- Pymem for memory access
- NumPy for scanning
- structlog for logging
- Console output only

**Phase 2 stack (add GUI):**
- Add Dear PyGui for overlay
- OR PyOpenGL if transparency required

### Expected Features

**Must have (table stakes):**
- Process attachment — Connect to game by process name or PID
- Memory reading (read-only) — ReadProcessMemory with PROCESS_VM_READ permissions
- Basic data type support — int32, float32 minimum for coordinates
- Position extraction (X/Y) — Read player position from memory addresses
- Real-time updates — Polling loop at 100-500ms (2-10 Hz typical)
- Basic visual display — Simple window showing coordinates (Tkinter for MVP, upgrade to Dear PyGui later)
- Multi-entity tracking — Track player + NPCs/other players simultaneously
- Error handling — Graceful failures when game closes/crashes
- Data export (CSV/JSON) — Timestamp + position data saved to file

**Should have (competitive differentiators):**
- Visual minimap/radar overlay — 2D spatial representation of entity positions
- Distance calculation and alerts — Notify when entities approach (Euclidean distance, threshold triggers)
- Entity filtering by type — Focus on specific NPCs/players, reduce noise
- Automatic pattern scanning (AOB) — Signature scanning with wildcards to find dynamic addresses, no manual offset hunting
- Persistent offset configuration — Save patterns to config file, auto-rescan on launch
- Logging with metadata — Entity name, type, timestamp, session ID for rich analysis
- Real-time performance overlay — Show FPS, poll rate, memory stats for diagnostics
- Coordinate history/trail — Store recent positions, visualize movement paths on minimap
- Hotkey controls — Toggle features without window focus

**Defer (v2+):**
- Multi-process support — Track multiple game instances (useful for multi-boxing)
- Session replay — Load CSV data and animate positions with time controls
- Export to external tools — Formats compatible with Excel, mapping software, databases

**Explicitly avoid (anti-features):**
- Memory writing (WriteProcessMemory) — Violates game ToS, triggers anti-cheat, ethical concerns
- Kernel-level operations — Unnecessary security risk, complex, triggers anti-cheat
- Process injection/DLL injection — High detection risk, overkill for read-only
- Automated gameplay/botting — Crosses line into cheating
- Network packet manipulation — Illegal in many jurisdictions
- Anti-anti-cheat bypasses — Arms race with developers, legal gray area

### Architecture Approach

Use Producer-Consumer pattern with thread-safe queues to decouple memory reading from visualization/logging. Memory Reader (producer) runs in Thread 1, polls game process at fixed rate, parses raw bytes into entity data, and pushes to Entity Manager via queue. Entity Manager (domain model) maintains entity registry, tracks state, calculates deltas, and broadcasts updates to Logger Service (Thread 2) and Display Service (main thread or Thread 3). This prevents UI lag from blocking memory reads and enables swapping consumers (e.g., replay from log instead of live reading).

**Major components:**
1. **Memory Reader** (producer thread) — Attach to process, read memory at intervals, parse raw bytes into entity data, handle process restart/crash
2. **Entity Manager** (domain model) — Track entities (player, NPCs, others), maintain entity state registry, calculate deltas, manage entity lifecycle
3. **Logger Service** (consumer thread) — Write entity positions/events to disk (JSON/CSV), handle file rotation
4. **Display Service** (consumer, main/separate thread) — Render real-time minimap/grid, update UI elements, handle user input
5. **Config Manager** (stateless) — Load/validate configuration (addresses, offsets, polling rate)
6. **Coordinator** (application layer) — Initialize components, start/stop threads, handle shutdown coordination

**Key patterns to follow:**
- Address Abstraction Layer — Separate memory address representation from reading logic; use MemoryAddress class with base + offset chains
- Entity-Component Model (lightweight) — Represent entities as TypedDict with Position component; flexible, Python-idiomatic
- Polling with Adaptive Rate — Fast polling when game running (60 Hz), slow backoff when process not found (1 Hz)
- Structured JSON Logging — Log entity data as JSON lines (JSONL) for machine-readable, flexible schema
- MVC Separation — Display logic (view) separated from entity state (model); display is replaceable (Tkinter → Pygame)

**Build order (critical dependency chain):**
1. Phase 1: Memory Reader + Address Abstraction (foundational)
2. Phase 2: Entity Manager (depends on Memory Reader)
3. Phase 3: Logger Service (depends on Entity Manager, easier than Display)
4. Phase 4: Display Service (depends on Entity Manager, most complex)
5. Phase 5: Integration & Polish (depends on all)

### Critical Pitfalls

1. **Hardcoded Memory Addresses** — Tool breaks completely after every game update; addresses change with each patch. **Prevention:** Use pattern/signature scanning from day one, scan for CODE (assembly instructions) not DATA values, use wildcards for bytes that change. **Phase impact:** Must establish pattern scanning in Architecture phase, cannot defer.

2. **Insufficient Process Permissions** — ReadProcessMemory fails silently with ACCESS_DENIED errors. **Prevention:** Request PROCESS_VM_READ | PROCESS_QUERY_INFORMATION permissions, check OpenProcess return value, test on Windows 10/11 with different UAC settings, provide clear error messages. **Phase impact:** Add to "Basic Memory Reading" phase initially.

3. **Pointer Chain Errors** — Multi-level pointer chains fail unpredictably; work in starting area but break after teleporting. **Prevention:** Use Cheat Engine pointer scanner, limit depth to 4-5 levels, verify chains persist across game restarts, test in multiple game states (different maps/zones). **Phase impact:** Pointer discovery is its own phase, don't combine with basic reading.

4. **Anti-Cheat False Positives** — Game detects memory reading as cheating, bans account even though tool is read-only. **Prevention:** CRITICAL — research if Imperium AO has anti-cheat BEFORE building, test with throwaway accounts, stay read-only, minimize reading frequency (100-500ms), don't inject DLLs, avoid obvious tool names. **Phase impact:** Research phase MUST investigate anti-cheat before any development; this is a project viability question.

5. **Python ctypes Performance Overhead** — Tool lags game or consumes excessive CPU; reading positions 60 times per second causes frame drops. **Prevention:** Read X and Y in single ReadProcessMemory call (read struct, not individual values), use byref() instead of pointer() for 2-3x speedup, limit polling to 10-30 Hz, batch operations. **Phase impact:** Performance optimization is dedicated phase AFTER basic functionality works.

## Implications for Roadmap

Based on research, suggested phase structure follows the architecture's dependency chain and prioritizes de-risking critical pitfalls early.

### Phase 1: Core Memory Reading (Foundation)
**Rationale:** Everything depends on ability to read memory. Must prove feasibility and establish pattern scanning foundation before building higher layers. Addresses Pitfall 1 (hardcoded addresses) and Pitfall 2 (permissions) immediately.

**Delivers:**
- Process attachment by name
- Address abstraction layer (base + offset chains)
- Basic pattern scanning (AOB with wildcards)
- Read X/Y coordinates for player
- Console output for validation

**Addresses features:**
- Process attachment (table stakes)
- Memory reading basic types (table stakes)
- Position extraction player only (table stakes)
- Automatic pattern scanning (differentiator — must have from start)

**Avoids pitfalls:**
- Pitfall 1 (hardcoded addresses) — pattern scanning from day one
- Pitfall 2 (insufficient permissions) — proper OpenProcess with error handling
- Pitfall 6 (data type mismatches) — verify types in Cheat Engine first

**Stack:** Pymem 1.14.0, NumPy 2.3+ for pattern scanning, Python 3.10-3.12

### Phase 2: Entity Management (Domain Model)
**Rationale:** Defines data structures and entity lifecycle before adding consumers. Needed to support multi-entity tracking (table stakes feature). Builds on Phase 1's memory reading to create domain model.

**Delivers:**
- Entity registry (dict-based, lightweight ECS)
- Multi-entity tracking (player + NPCs + other players)
- Entity type classification
- Update logic (add/update/remove entities)
- Real-time updates via polling loop (200ms intervals / 5 Hz)

**Addresses features:**
- Multi-entity tracking (table stakes)
- Real-time updates (table stakes)
- Entity filtering by type (differentiator — foundation for later)

**Avoids pitfalls:**
- Pitfall 3 (pointer chain errors) — test pointers across game restarts, multiple zones
- Pitfall 10 (not handling process crash) — implement process monitoring
- Pitfall 12 (reading too frequently) — reasonable polling rate (200ms)

**Stack:** Builds on Phase 1 (Pymem), adds entity data structures (TypedDict)

### Phase 3: Logging Service (First Consumer)
**Rationale:** Easier to implement than display, provides observable output for validation. Logging proves the Producer-Consumer architecture works before tackling complex GUI. Delivers immediate value (movement data for analysis).

**Delivers:**
- JSON/CSV logger with timestamps
- Queue-based consumer pattern
- Position data export
- Metadata logging (entity type, name, session ID)

**Addresses features:**
- Data export CSV/JSON (table stakes)
- Logging with metadata (differentiator)

**Avoids pitfalls:**
- Pitfall 7 (handle leaks) — proper cleanup with try/finally
- Establishes thread-safe queue pattern for Phase 4 (Display)

**Stack:** structlog 25.5.0 for JSON logging, Python queue.Queue for threading

### Phase 4: Display Service (Second Consumer)
**Rationale:** Most complex component; requires working entity data to be useful. Building after Logger proves architecture works reduces risk. This is where GUI framework choice matters (Tkinter MVP vs Dear PyGui performance).

**Delivers:**
- Basic visual display (Tkinter window for MVP)
- Real-time coordinate updates shown in UI
- OR upgrade to Dear PyGui for performance (90 FPS)
- World-to-screen transformation
- MVC separation (display replaceable)

**Addresses features:**
- Basic visual display (table stakes)
- Real-time performance overlay (differentiator — show FPS, poll rate)
- Foundation for minimap/radar (defer to v2)

**Avoids pitfalls:**
- Anti-pattern 1 (direct memory reading in UI thread) — use queue-based consumer
- Anti-pattern 5 (mixing Tkinter and Pygame) — choose one framework
- Pitfall 5 (ctypes performance) — profile first, optimize if needed

**Stack:** Dear PyGui (recommended) OR Tkinter (MVP fallback), pygame for Phase 5 if needed

### Phase 5: Advanced Features (Polish)
**Rationale:** After core functionality works, add differentiators that enhance usability and competitive positioning. Minimap, distance alerts, coordinate trails.

**Delivers:**
- Visual minimap/radar overlay
- Distance calculation and alerts
- Coordinate history/trail visualization
- Hotkey controls
- Error recovery and auto-reconnect
- Configuration file for addresses/offsets

**Addresses features:**
- Visual minimap/radar (differentiator)
- Distance calculation and alerts (differentiator)
- Coordinate history/trail (differentiator)
- Hotkey controls (differentiator)
- Persistent offset configuration (differentiator)

**Avoids pitfalls:**
- Pitfall 4 (anti-cheat) — minimize read frequency, stay external
- Pitfall 11 (hardcoded process name) — support multiple names, configurable

**Stack:** PyOpenGL + GLFW if Dear PyGui transparency proves blocking

### Phase Ordering Rationale

- **Foundation first (Phase 1):** Memory reading is the critical path; if it doesn't work, nothing else matters. Pattern scanning must be established early to avoid Pitfall 1.
- **Domain model second (Phase 2):** Entity management defines the data structures both consumers (Logger, Display) depend on. Building it before consumers avoids rework.
- **Logging before Display (Phase 3 then 4):** Logging is simpler and proves the Producer-Consumer architecture. Display is complex (GUI framework, rendering) and benefits from validated entity data.
- **Polish last (Phase 5):** Advanced features (minimap, distance alerts) are differentiators but not table stakes. Build after core loop works to avoid feature creep delaying MVP.

**Dependency-driven grouping:**
- Phases 1-2 are foundational (memory → entities)
- Phases 3-4 are consumers (logger → display)
- Phase 5 is enhancement (polish)

**Risk mitigation:**
- Anti-cheat research happens in Phase 0 (pre-development)
- Pattern scanning (Pitfall 1 mitigation) happens in Phase 1 (cannot defer)
- Pointer discovery (Pitfall 3) is tested in Phase 2 with entity management
- Performance optimization (Pitfall 5) happens in Phase 4-5 after profiling

### Research Flags

**Phases likely needing deeper research during planning:**

- **Phase 1 (Core Memory Reading):** Pattern scanning implementation details; specific AOB signature syntax for Pymem/NumPy; Cheat Engine workflow for finding initial patterns. MEDIUM complexity.

- **Phase 2 (Entity Management):** How to distinguish player vs NPC vs other players in Imperium AO memory; entity type identification; memory structure for entity arrays. GAME-SPECIFIC, requires community research or reverse engineering.

- **Phase 3 (Pointer Discovery):** Finding stable pointer chains for Imperium AO; testing across game restarts, zone changes; understanding pointer scanner results. HIGH complexity, game-specific.

- **Phase 4 (Display Service):** Dear PyGui transparent overlay implementation; fallback to PyOpenGL if transparency blocking; world-to-screen coordinate transformation. MEDIUM complexity, well-documented but needs integration research.

**Phases with standard patterns (skip research-phase):**

- **Phase 3 (Logging Service):** Structured logging with structlog is well-documented; queue-based consumer is standard Python threading pattern. LOW complexity.

- **Phase 5 (Advanced Features):** Hotkeys, configuration files, distance calculation are standard patterns; no domain-specific research needed. MEDIUM complexity but documented.

### Critical Pre-Development Research

**MUST complete before Phase 1 begins:**

1. **Anti-cheat investigation:** Join Imperium AO community forums/Discord, search for existing memory tools (Cheat Engine tables), ask about anti-cheat and community stance on memory reading, verify if game has kernel-mode anti-cheat. **This determines project viability.**

2. **Game architecture verification:** Confirm if Imperium AO/Classic is 32-bit or 64-bit, find initial memory addresses manually with Cheat Engine, verify X/Y positions are client-side (not server-authoritative), test if addresses persist across game restarts. **This determines technical feasibility.**

3. **Community stance:** Understand if memory reading is tolerated or considered cheating in the community; check if similar tools exist; determine ethical boundaries. **This determines project acceptance.**

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Pymem, NumPy, structlog are actively maintained with verified docs (2024-2025 releases); Dear PyGui transparency is MEDIUM (feature limitation, fallback available) |
| Features | HIGH | Core features verified with official docs; table stakes vs differentiators clear from domain research; complexity estimates from multiple sources |
| Architecture | MEDIUM-HIGH | Producer-Consumer pattern is HIGH confidence (standard); Entity-Component model adapted from ECS research; Display architecture has known Tkinter/Pygame integration challenges |
| Pitfalls | MEDIUM | General game memory reading patterns are well-documented (HIGH); anti-cheat landscape 2026 is rapidly evolving (MEDIUM); Imperium AO specifics are LOW (needs community verification) |

**Overall confidence:** MEDIUM

**Why MEDIUM not HIGH:**
- Core technical stack and patterns are HIGH confidence (Pymem, NumPy, Producer-Consumer architecture)
- Imperium AO/Classic specifics are LOW confidence (anti-cheat unknown, memory structure unknown, community stance unknown)
- Anti-cheat detection risk is inherent and unpredictable (even with research)
- GUI transparency requirements may force fallback from Dear PyGui to PyOpenGL

### Gaps to Address

**Game-Specific Unknowns (requires community research):**
- Does Imperium AO have any anti-cheat system? (CRITICAL — determines viability)
- What is community stance on memory reading tools? (IMPORTANT — determines acceptance)
- Is the game 32-bit or 64-bit? (EASY — check executable)
- Are X/Y positions client-side or server-authoritative? (MEDIUM — test with Cheat Engine)
- Do memory addresses change frequently with game updates? (MEDIUM — check update history)
- How to distinguish entity types in memory? (HARD — requires reverse engineering)

**Technical Unknowns (can be resolved during Phase 1):**
- Actual memory addresses and offset chains for Imperium AO (requires Cheat Engine work)
- Pattern signatures that survive game updates (requires finding stable code patterns)
- Optimal polling frequency for Imperium AO (can test and tune)
- Whether Dear PyGui transparency works or needs PyOpenGL fallback (can test in Phase 4)

**How to handle gaps during planning/execution:**
- Phase 0 (pre-dev): Join community, research anti-cheat, test with burner account FIRST
- Phase 1: Use Cheat Engine to manually find addresses before writing code
- Phase 2: Start with player-only tracking; add NPC/other player identification after proving basic read works
- Phase 3: Test pointer chains extensively across game restarts and zone changes
- Phase 4: Have Dear PyGui → PyOpenGL fallback plan ready if transparency fails

## Sources

### Primary (HIGH confidence)

**Stack Research:**
- Pymem PyPI (https://pypi.org/project/Pymem/) — Version 1.14.0, Oct 2024 release verified
- Pymem GitHub (https://github.com/srounet/Pymem) — Active maintenance, 360 stars, Discord community
- NumPy documentation — 162x speedup claim, vectorized operations for pattern scanning
- structlog GitHub (https://github.com/hynek/structlog) — Version 25.5.0, Oct 2025 release
- Dear PyGui GitHub Issue #2528 — Transparency feature limitation documented

**Architecture Research:**
- Python threading documentation — Queue.Queue thread safety, threading vs multiprocessing
- Producer-Consumer Pattern in Python Threading (https://superfastpython.com/thread-producer-consumer-pattern-in-python/)
- pygamehack PyPI (https://pypi.org/project/pygamehack/) — Address abstraction pattern verified

**Features Research:**
- Pymem documentation (https://pymem.readthedocs.io/en/stable/api_pymem.html) — Memory reading API
- ReadProcessMemory MSDN (https://learn.microsoft.com/en-us/windows/win32/api/memoryapi/nf-memoryapi-readprocessmemory) — Official Windows API docs

### Secondary (MEDIUM confidence)

**Stack Alternatives:**
- PyMemoryEditor PyPI — Alternative library, more batteries-included but heavier
- memorpy GitHub — Cross-platform but minimally maintained
- overlayGUI GitHub — Fallback for transparent overlays if Dear PyGui fails

**Architecture Patterns:**
- Entity Component System FAQ (https://github.com/SanderMertens/ecs-faq) — Adapted for lightweight Python ECS
- Python JSON Logger (https://github.com/madzak/python-json-logger) — Structured logging pattern

**Pitfalls:**
- Guided Hacking: External & Internal Pattern Scanning Guide — Pattern scanning techniques
- Cheat Engine Wiki: Multi-level Pointers — Pointer chain discovery process
- Game Hacking Academy: Memory Scanner — Memory protection flags, VirtualQueryEx

### Tertiary (LOW confidence, needs validation)

**Anti-Cheat (WebSearch-only, rapidly evolving):**
- Medium: Securing Game Code in 2025 — Modern anti-cheat techniques overview
- arXiv: A Systematic Review of Anti-Cheat — Academic research, may not reflect 2026 state
- Cheat Engine Forum discussions — Community consensus on detection, anecdotal

**Performance Claims (not benchmarked for this domain):**
- NumPy 162x speedup claim (verified in general docs but not for memory scanning)
- Dear PyGui 90 FPS vs Tkinter 20 FPS (community benchmarks, not official)

**Imperium AO Specifics:**
- NONE — No game-specific research completed; all assumptions based on "older game likely 32-bit without modern anti-cheat"

---
*Research completed: 2026-01-29*
*Ready for roadmap: YES (pending Phase 0 anti-cheat community research)*
