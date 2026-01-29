# Feature Landscape

**Domain:** Game Memory Reading and Position Tracking Tools
**Researched:** 2026-01-29

## Table Stakes

Features users expect. Missing = product feels incomplete.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Process attachment** | Must connect to target game process | Low | Core capability - attach by process name or PID |
| **Memory reading (read-only)** | Foundation for all tracking | Low | ReadProcessMemory with proper access rights (PROCESS_VM_READ) |
| **Basic data type support** | Must read integers, floats for coordinates | Low | int32, float32 minimum; also char, short, double for flexibility |
| **Position extraction (X/Y)** | Primary use case | Medium | Read player position from memory addresses; requires finding correct offsets |
| **Real-time updates** | Position data must be current | Medium | Polling loop with reasonable refresh rate (100-500ms typical) |
| **Basic visual display** | Users expect to see tracked data | Medium | Simple window showing coordinates; Tkinter or pygame for Python |
| **Multi-entity tracking** | Track player + others/NPCs | Medium | Manage multiple memory addresses simultaneously; array or list structures |
| **Error handling** | Graceful failures when game closes | Low | Detect process termination, handle memory read failures |
| **Data export (CSV/JSON)** | Save session data for analysis | Low | Timestamp + position data written to file; CSV is standard format |

## Differentiators

Features that set product apart. Not expected, but valued.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Visual minimap/radar overlay** | See relative positions spatially | High | 2D representation with dots/markers for entities; requires coordinate translation |
| **Distance calculation and alerts** | Notify when entities approach | Medium | Calculate Euclidean distance; trigger alerts at thresholds (e.g., <50 units) |
| **Entity filtering by type** | Focus on specific NPCs/players | Medium | Filter by entity type ID or name; reduces noise |
| **Automatic pattern scanning (AOB)** | No manual offset hunting | High | Signature/pattern scanning with wildcards to find dynamic addresses |
| **Persistent offset configuration** | Survives game updates (with AOB) | Medium | Save patterns to config file; auto-rescan on launch |
| **Logging with metadata** | Rich context for analysis | Low | Add entity name, type, timestamp, session ID to logs |
| **Real-time performance overlay** | Show FPS, poll rate, memory stats | Low | Diagnostic info overlaid or in separate panel |
| **Coordinate history/trail** | Visualize movement paths | Medium | Store recent positions; draw lines/trails on minimap |
| **Multi-process support** | Track multiple game instances | Medium | Useful for multi-boxing; manage separate handles |
| **Hotkey controls** | Toggle features without focus | Low | Global hotkeys for pause/resume, save snapshot, clear display |
| **Session replay** | Replay recorded sessions visually | High | Load CSV data and animate positions; time controls |
| **Export to external tools** | Integration with analytics/mapping | Low | Export formats compatible with Excel, mapping tools, databases |

## Anti-Features

Features to explicitly NOT build. Common mistakes in this domain.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| **Memory writing (WriteProcessMemory)** | Violates game ToS; triggers anti-cheat; ethical concerns | Stay read-only. No value modification, no game state manipulation |
| **Kernel-level operations** | Unnecessary security risk; complex; triggers anti-cheat | Use userland API (ReadProcessMemory); sufficient for read-only tracking |
| **Process injection/DLL injection** | High detection risk; overkill for read-only | External tool accessing memory via Windows API handles |
| **Automated gameplay/botting** | Crosses line into cheating | Tool is for observation/analysis only; user makes decisions |
| **Network packet manipulation** | Illegal in many jurisdictions; ban risk | Stick to local memory reading; passive observation |
| **Anti-anti-cheat bypasses** | Arms race with game developers; legal gray area | Accept that some games cannot be tracked due to anti-cheat |
| **Obfuscation to avoid detection** | Implies malicious intent | Be transparent; tool is for personal analysis, not competitive advantage |
| **Auto-update of game offsets from third parties** | Security risk (supply chain attack); trust issues | User provides offsets or tool discovers them locally via pattern scanning |

## Feature Dependencies

```
Process Attachment (required by all)
    └── Memory Reading (basic data types)
        ├── Position Extraction (X/Y)
        │   ├── Real-time Updates (polling loop)
        │   │   ├── Basic Visual Display
        │   │   │   └── Visual Minimap/Radar (optional upgrade)
        │   │   ├── Multi-entity Tracking
        │   │   │   └── Entity Filtering by Type (optional)
        │   │   └── Distance Calculation and Alerts (requires multi-entity)
        │   └── Data Export (CSV/JSON)
        │       └── Logging with Metadata (optional upgrade)
        │           └── Session Replay (requires rich logs)
        └── Automatic Pattern Scanning (AOB)
            └── Persistent Offset Configuration (depends on AOB)

Independent Features:
- Error Handling (spans all features)
- Hotkey Controls (enhances usability)
- Real-time Performance Overlay (diagnostic)
- Export to External Tools (extends data export)
```

## MVP Recommendation

For MVP, prioritize:
1. **Process attachment** - Connect to game by process name
2. **Memory reading (basic types)** - Read int32 and float32 values
3. **Position extraction (player only)** - Read X/Y coordinates for player character
4. **Real-time updates** - Poll at 200ms intervals (5 FPS); display in console or simple window
5. **Basic visual display** - Tkinter window showing current X/Y coordinates in real-time
6. **Data export (CSV)** - Log timestamp, X, Y to CSV file on button press or interval
7. **Error handling** - Detect if process closes; graceful exit

This MVP proves the core concept (reading game memory positions) and provides immediate value (seeing your position, logging movement).

Defer to post-MVP:
- **Multi-entity tracking**: Adds complexity (multiple addresses, dynamic entity lists); build after single-entity works
- **Visual minimap/radar**: High complexity; requires coordinate system understanding, UI work; v2.0 feature
- **Automatic pattern scanning**: Complex reverse engineering; initially support manual offset input from user
- **Distance alerts**: Requires multi-entity first; add once tracking multiple entities
- **Entity filtering**: Depends on multi-entity tracking working; optimization for later
- **Session replay**: Nice-to-have; requires polished logging first
- **Hotkey controls**: Quality-of-life improvement; not critical for initial testing

## Feature Complexity Analysis

| Complexity Tier | Features | Estimated Effort | Technical Challenges |
|-----------------|----------|------------------|----------------------|
| **Low** | Process attachment, basic memory reading, CSV export, error handling, hotkeys, metadata logging | 1-3 days | Well-documented APIs (pymem, ctypes); standard Python libraries |
| **Medium** | Position extraction, real-time polling, multi-entity tracking, distance calculations, entity filtering, coordinate history, persistent config | 5-10 days | Memory address discovery (trial and error); managing state for multiple entities; coordinate math |
| **High** | Visual minimap/radar, automatic pattern scanning (AOB), session replay with animation | 2-4 weeks | UI complexity (pygame layers, overlays); AOB requires reverse engineering skills; replay needs animation framework |

## Domain-Specific Considerations

### Performance
- **Polling frequency**: 100-500ms is typical; faster drains resources, slower feels laggy
- **Memory access overhead**: ReadProcessMemory has ~1ms overhead per call; batch reads where possible
- **Visual rendering**: 30-60 FPS for overlays; separate thread to avoid blocking memory reads

### Game Compatibility
- **32-bit vs 64-bit**: Python process must match game architecture (use 64-bit Python for 64-bit games)
- **Anti-cheat detection**: Read-only memory access is generally safe but not guaranteed; modern anti-cheats (EAC, BattlEye) may still flag
- **Dynamic addresses**: Game updates change memory offsets; pattern scanning or manual offset updates needed

### User Experience
- **Minimize disruption**: Overlay should be toggle-able; hotkeys to hide/show
- **Visual clarity**: Use distinct colors for player (green), friendlies (blue), hostiles (red), NPCs (yellow)
- **Configuration**: Allow users to customize poll rate, alert thresholds, entity types to track
- **Debugging info**: Show current memory addresses, read success/failure, poll rate for troubleshooting

### Ethical Boundaries
- **Read-only principle**: Never write to memory; this is the line between analysis tool and cheat
- **Passive observation**: Tool shows information; user interprets and acts; no automation
- **Single-player vs multiplayer**: Tool is more ethically acceptable for single-player or PvE analysis; using in competitive multiplayer is gray area
- **Transparency**: Tool should not hide its presence or obfuscate behavior

## Sources

### Memory Scanning and Reading
- [GitHub memory-scanner topic](https://github.com/topics/memory-scanner) - Catalog of memory scanning projects
- [GitHub memory-reading topic](https://github.com/topics/memory-reading) - Memory reading libraries and tools
- [Pymem documentation](https://pymem.readthedocs.io/en/stable/api_pymem.html) - Official Python memory manipulation library (HIGH confidence)
- [mem-edit on PyPI](https://pypi.org/project/mem-edit/) - Alternative Python memory editing library
- [memorpy on GitHub](https://github.com/n1nj4sec/memorpy) - Cross-platform Python memory manipulation

### Position Tracking and Visualization
- [MDPI Mini-Map Design Features](https://www.mdpi.com/2220-9964/12/2/58) - Academic analysis of minimap design in games
- [Mini-map Wikipedia](https://en.wikipedia.org/wiki/Mini-map) - Overview of minimap conventions
- [Fred Emmott - In-Game Overlays: How They Work](https://fredemmott.com/blog/2022/05/31/in-game-overlays.html) - Technical implementation details
- [Valorant Tracker Guide 2026](https://esportbonus.com/valorant-tracker-guide-2026/) - Modern game tracker features
- [Xaero's Minimap Mod](https://www.aadhu.com/2024/12/xaeros-minimap-mod-1-21-4-1-20-1-radar-waypoint-zoom/) - Feature-rich minimap implementation

### Data Logging and Export
- [GameAnalytics Data Export](https://gameanalytics.com/docs/item/data-export) - Industry standard for game data export
- [Steam Monitor GitHub](https://github.com/misiektoja/steam_monitor) - Example of CSV logging for game data
- [Raw Game Data Delivery](https://www.gameanalytics.com/pipelineiq/data-export) - Real-time data streaming practices

### Pattern Scanning and AOB
- [GitHub aob-scan topic](https://github.com/topics/aob-scan) - AOB scanning libraries and tools
- [Guided Hacking - C++ Signature Scan Tutorial](https://guidedhacking.com/threads/c-signature-scan-pattern-scanning-tutorial.3981/) - Pattern scanning techniques
- [Guided Hacking - External & Internal Pattern Scanning](https://guidedhacking.com/threads/external-internal-pattern-scanning-guide.14112/) - Comprehensive pattern scanning guide
- [VM1 Pattern Scanner GitHub](https://github.com/1hAck-0/VM1) - Modern pattern scanner implementation

### Anti-Cheat and Ethics
- [Cheat Engine Forum - Can Anti Cheat Detect Memory Reading](https://www.cheatengine.org/forum/viewtopic.php?t=386354) - Community discussion on detection
- [CanuteTheGreat - Technical Analysis of Cheating](https://blog.canutethegreat.com/index.php/2025/10/27/technical-analysis-of-cheating-in-video-games-methods-detection-and-countermeasures/) - Modern anti-cheat analysis
- [Medium - How Game Developers Detect Cheating](https://medium.com/@amol346bhalerao/how-game-developers-detect-and-stop-cheating-in-real-time-0aa4f1f52e0c) - Anti-cheat detection methods

### Entity Tracking Features
- [Entity ProximityDetector Mod](https://1minecraft.net/entity-proximitydetector-mod/) - Distance alerts and filtering
- [Entity Distance Mod CurseForge](https://www.curseforge.com/minecraft/mc-mods/entity-distance-1-12-2) - Adjustable tracking distances
- [EntityTrackerFixer SpigotMC](https://www.spigotmc.org/resources/entitytrackerfixer-1-13-1-20-6-support-optimize-your-server.114924/) - Entity tracking optimization

## Confidence Assessment

| Category | Confidence | Reason |
|----------|------------|--------|
| Core features (memory reading, process attachment) | HIGH | Verified with pymem official docs; well-established Windows API patterns |
| Visualization features (minimap, overlay) | MEDIUM | Multiple WebSearch sources agree; verified with technical blog posts on overlays |
| Advanced features (AOB scanning, pattern matching) | MEDIUM | GitHub projects and tutorials verify features exist; complexity estimates from community sources |
| Anti-cheat considerations | LOW | Based on forum discussions and blog posts; varies by game; no official anti-cheat documentation |
| Performance benchmarks | LOW | WebSearch-only claims (e.g., "gigabytes per second"); not verified in official docs |
