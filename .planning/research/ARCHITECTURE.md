# Architecture Patterns: Python Game Memory Reader

**Domain:** Game memory reading and entity tracking tools
**Researched:** 2026-01-29
**Confidence:** MEDIUM-HIGH

## Executive Summary

Python-based game memory readers follow a layered architecture separating memory access, data management, and presentation concerns. The dominant pattern is a **Producer-Consumer** architecture where memory reading (producer) runs independently from visualization/logging (consumer), connected via thread-safe queues. This enables real-time updates without blocking the UI or data collection.

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Application Layer                       │
│  ┌───────────────┐  ┌──────────────┐  ┌─────────────────┐  │
│  │   CLI/Main    │  │    Config    │  │  Coordinators   │  │
│  └───────┬───────┘  └──────────────┘  └────────┬────────┘  │
└──────────┼────────────────────────────────────────┼─────────┘
           │                                        │
┌──────────┼────────────────────────────────────────┼─────────┐
│          │         Core Domain Layer              │         │
│  ┌───────▼────────┐     ┌──────────────────┐     │         │
│  │  Memory Reader │────▶│  Entity Manager  │◀────┘         │
│  │   (Producer)   │     │  (Domain Model)  │               │
│  └───────┬────────┘     └──────┬───────────┘               │
│          │ Queue                │ Queue                     │
│  ┌───────▼────────┐     ┌──────▼───────────┐               │
│  │ Logger Service │     │ Display Service  │               │
│  │   (Consumer)   │     │   (Consumer)     │               │
│  └────────────────┘     └──────────────────┘               │
└─────────────────────────────────────────────────────────────┘
           │                      │
┌──────────┼──────────────────────┼──────────────────────────┐
│          │   Infrastructure Layer         │                │
│  ┌───────▼────────┐     ┌────────▼────────┐               │
│  │  File System   │     │  GUI Framework  │               │
│  │  (CSV/JSON)    │     │ (Tkinter/Pygame)│               │
│  └────────────────┘     └─────────────────┘               │
└─────────────────────────────────────────────────────────────┘
```

## Component Boundaries

| Component | Responsibility | Communicates With | State |
|-----------|---------------|-------------------|-------|
| **Memory Reader** | Attach to process, read memory at intervals, parse raw bytes into entity data | Entity Manager (via queue) | Stateless (reads only) |
| **Entity Manager** | Track entities (player, NPCs, others), maintain entity state, calculate deltas | Memory Reader (receives), Logger Service (sends), Display Service (sends) | Stateful (entity registry) |
| **Logger Service** | Write entity positions/events to disk (CSV/JSON), handle file rotation | Entity Manager (receives) | Stateless (write-only) |
| **Display Service** | Render real-time minimap/grid, update UI elements, handle user input | Entity Manager (receives) | Stateful (UI state) |
| **Config Manager** | Load/validate configuration (addresses, offsets, polling rate) | All components (provides config) | Stateless (read config) |
| **Coordinator** | Initialize components, start/stop threads, handle shutdown | All components (orchestrates) | Stateful (lifecycle) |

### Key Boundaries

**Memory Reader ↔ Entity Manager**: One-way communication via queue. Memory reader produces raw position data; entity manager consumes and interprets.

**Entity Manager ↔ Consumers (Logger/Display)**: Separate queues for each consumer. Entity manager broadcasts updates to both logging and display without coupling them.

**Display Service ↔ User**: Display owns the event loop (Tkinter `mainloop()` or Pygame loop). User input handled within display component, may trigger events back to coordinator.

## Data Flow

### Startup Flow
```
1. Coordinator loads Config
2. Coordinator creates Entity Manager
3. Coordinator creates Memory Reader with config (addresses, offsets)
4. Coordinator creates Logger Service and Display Service
5. Coordinator starts Memory Reader thread
6. Coordinator starts Logger Service thread
7. Coordinator starts Display Service (main thread or separate)
```

### Runtime Flow
```
┌──────────────┐  1. Poll        ┌────────────────┐
│ Game Process │◀────────────────│ Memory Reader  │
│   (AO.exe)   │                 │   (Thread 1)   │
└──────────────┘                 └────────┬───────┘
                                          │ 2. Parse
                                          ▼
                                 ┌────────────────┐
                                 │ Entity Manager │
                                 │  (Main/Queue)  │
                                 └───┬────────┬───┘
                         3. Enqueue  │        │ 3. Enqueue
                    ┌────────────────┘        └─────────────┐
                    ▼                                       ▼
         ┌─────────────────┐                    ┌──────────────────┐
         │ Logger Service  │                    │ Display Service  │
         │   (Thread 2)    │                    │   (Main/Thread)  │
         └────────┬────────┘                    └────────┬─────────┘
                  │ 4. Write                             │ 4. Render
                  ▼                                      ▼
           ┌──────────────┐                      ┌──────────────┐
           │ position.csv │                      │  Minimap UI  │
           └──────────────┘                      └──────────────┘
```

### Shutdown Flow
```
1. User triggers shutdown (Ctrl+C, window close)
2. Coordinator sets stop event
3. Memory Reader thread exits polling loop
4. Entity Manager flushes queues
5. Logger Service writes final entries, closes file
6. Display Service closes window
7. Coordinator joins all threads
8. Exit cleanly
```

## Patterns to Follow

### Pattern 1: Producer-Consumer with Queue.Queue
**What:** Thread-safe communication between memory reading and consumers using `queue.Queue`.

**When:** Always. Memory reading is I/O-bound; consumers may block (file writes, UI rendering).

**Why:** Decouples memory reading speed from consumer speed. Prevents UI lag from blocking memory reads.

**Example:**
```python
import queue
import threading

class MemoryReader:
    def __init__(self, output_queue: queue.Queue):
        self.queue = output_queue
        self.running = False

    def run(self):
        self.running = True
        while self.running:
            # Read memory
            entities = self.read_entities()
            # Non-blocking put with timeout
            try:
                self.queue.put(entities, timeout=0.1)
            except queue.Full:
                pass  # Drop frame if consumer is behind
            time.sleep(0.016)  # ~60 Hz polling

class EntityManager:
    def __init__(self, input_queue: queue.Queue):
        self.queue = input_queue
        self.entities = {}

    def process_updates(self):
        try:
            # Non-blocking get
            entities = self.queue.get_nowait()
            self.update_entities(entities)
        except queue.Empty:
            pass  # No new data
```

**Confidence:** HIGH (Standard Python threading pattern, verified in multiple sources)

### Pattern 2: Address Abstraction Layer
**What:** Separate memory address representation from memory reading logic.

**When:** When dealing with dynamic addresses (base + offset chains).

**Why:** Game updates may change base addresses. Abstraction layer lets you update addresses without touching reader logic.

**Example:**
```python
from dataclasses import dataclass
from typing import List

@dataclass
class MemoryAddress:
    """Represents a memory address with offset chain"""
    base_name: str  # e.g., "AO.exe", "client.dll"
    offsets: List[int]  # Offset chain to follow

    def resolve(self, process_handle) -> int:
        """Resolve final address by following pointer chain"""
        addr = get_module_base(process_handle, self.base_name)
        for offset in self.offsets[:-1]:
            addr = read_pointer(process_handle, addr + offset)
        return addr + self.offsets[-1]

# Configuration
PLAYER_X = MemoryAddress("AO.exe", [0x00B3D4E0, 0x18, 0x4C])
PLAYER_Y = MemoryAddress("AO.exe", [0x00B3D4E0, 0x18, 0x50])
```

**Confidence:** HIGH (pygamehack uses this pattern, verified in official docs)

### Pattern 3: Entity-Component Model (Lightweight)
**What:** Represent game entities as dictionaries with typed components.

**When:** When tracking multiple entity types (player, NPC, other players).

**Why:** Flexible, Python-idiomatic. Avoids heavyweight ECS framework overhead for simple position tracking.

**Example:**
```python
from typing import TypedDict, Literal

class Position(TypedDict):
    x: float
    y: float
    z: float  # If 3D

class Entity(TypedDict):
    id: int
    type: Literal["player", "npc", "other_player"]
    position: Position
    name: str
    last_seen: float  # timestamp

class EntityManager:
    def __init__(self):
        self.entities: dict[int, Entity] = {}

    def update_entity(self, entity_id: int, position: Position):
        if entity_id in self.entities:
            self.entities[entity_id]["position"] = position
            self.entities[entity_id]["last_seen"] = time.time()
        else:
            # New entity discovered
            self.entities[entity_id] = {
                "id": entity_id,
                "type": "unknown",
                "position": position,
                "name": f"Entity_{entity_id}",
                "last_seen": time.time()
            }
```

**Confidence:** MEDIUM (Common pattern but not game-memory-specific; adapted from ECS research)

### Pattern 4: Polling with Adaptive Rate
**What:** Memory reader polls at fixed rate, adapts if game not found or error.

**When:** Always. Game process may not be running initially.

**Why:** Responsive when game is active, low CPU when game not found.

**Example:**
```python
import time
import pymem
from pymem.exception import ProcessNotFound

class MemoryReader:
    def __init__(self, process_name: str, poll_rate_hz: float = 60):
        self.process_name = process_name
        self.poll_interval = 1.0 / poll_rate_hz
        self.error_backoff = 1.0  # seconds
        self.pm = None

    def run(self):
        while self.running:
            try:
                if self.pm is None:
                    self.pm = pymem.Pymem(self.process_name)
                    print(f"Attached to {self.process_name}")

                # Read memory at target rate
                entities = self.read_entities()
                self.queue.put(entities)
                time.sleep(self.poll_interval)

            except ProcessNotFound:
                if self.pm:
                    print(f"Lost connection to {self.process_name}")
                    self.pm = None
                time.sleep(self.error_backoff)  # Slower retry
            except Exception as e:
                print(f"Error: {e}")
                time.sleep(self.error_backoff)
```

**Confidence:** HIGH (Standard pattern for external process monitoring)

### Pattern 5: Structured JSON Logging
**What:** Log entity data as JSON lines (JSONL) rather than CSV.

**When:** When logging complex entity data (nested structures, variable fields).

**Why:** Machine-readable, flexible schema, supports metadata, easier to parse for analysis.

**Example:**
```python
import json
import logging
from pythonjsonlogger import jsonlogger

class EntityLogger:
    def __init__(self, output_path: str):
        self.logger = logging.getLogger("entity_logger")
        handler = logging.FileHandler(output_path)
        formatter = jsonlogger.JsonFormatter(
            '%(timestamp)s %(name)s %(level)s %(message)s'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)

    def log_entity(self, entity: Entity):
        self.logger.info(
            "entity_update",
            extra={
                "entity_id": entity["id"],
                "entity_type": entity["type"],
                "position": entity["position"],
                "timestamp": time.time()
            }
        )
```

**Alternative (CSV):** Use `csv.DictWriter` for simpler tabular data. JSON is preferred for real-time analysis tools.

**Confidence:** HIGH (Best practice from logging research, verified in multiple 2025/2026 sources)

### Pattern 6: Display Service with MVC Separation
**What:** Separate display logic (view) from entity state (model).

**When:** Always. Display should be replaceable (Tkinter → Pygame) without changing entity logic.

**Why:** Testability, flexibility, clean boundaries.

**Example:**
```python
class DisplayService:
    def __init__(self, entity_manager: EntityManager):
        self.entity_manager = entity_manager  # Model
        self.window = None  # View
        self.scale = 1.0

    def setup_ui(self):
        """Initialize Tkinter/Pygame window"""
        # View setup
        pass

    def update(self):
        """Called each frame"""
        # Get entity data from model (read-only)
        entities = self.entity_manager.get_all_entities()

        # Render view
        self.clear_canvas()
        for entity in entities:
            screen_pos = self.world_to_screen(entity["position"])
            self.draw_entity(screen_pos, entity["type"])

    def world_to_screen(self, position: Position) -> tuple[int, int]:
        """Convert world coordinates to screen pixels"""
        # View transformation logic
        return (int(position["x"] * self.scale),
                int(position["y"] * self.scale))
```

**Confidence:** HIGH (Standard MVC pattern, verified in UI architecture research)

## Anti-Patterns to Avoid

### Anti-Pattern 1: Direct Memory Reading in UI Thread
**What:** Calling memory read functions directly from UI event handlers or render loops.

**Why bad:** Memory reads can block (process suspended, debugging), freezing the UI. Creates tight coupling between memory access and presentation.

**Consequences:**
- Unresponsive UI
- Missed frames
- Difficult to test
- Can't swap memory source (e.g., replay from log)

**Instead:** Always use Producer-Consumer pattern. Memory reads in separate thread, UI consumes from queue.

**Confidence:** HIGH

### Anti-Pattern 2: Polling at Maximum Speed (No Sleep)
**What:** Tight loop reading memory without sleep between iterations.

**Why bad:** Wastes CPU, overloads queues, no benefit (game state updates ~60 Hz anyway).

**Consequences:**
- High CPU usage (10-30% for no reason)
- Power drain on laptops
- Queue bloat if consumers can't keep up
- Harder to debug (logs flooded)

**Instead:** Poll at reasonable rate (30-60 Hz). Use adaptive backoff on errors.

**Detection:** Task Manager shows Python process using >5% CPU continuously when idle.

**Confidence:** HIGH

### Anti-Pattern 3: Global State for Entity Data
**What:** Using module-level globals or singletons to store entity positions.

**Why bad:** Implicit coupling, threading issues, difficult to test, prevents multiple instances.

**Consequences:**
- Race conditions if multiple threads access
- Can't unit test components in isolation
- Can't run multiple readers (e.g., two game instances)

**Instead:** Pass EntityManager explicitly. Use queue-based communication. Consider dataclasses for state.

**Confidence:** HIGH

### Anti-Pattern 4: Hardcoded Memory Addresses in Reader Logic
**What:** Memory addresses and offsets embedded directly in read functions.

**Why bad:** Every game update requires code changes. Can't support multiple game versions.

**Consequences:**
- Brittle to game patches
- Can't switch between Classic and AO easily
- Difficult to share configurations

**Instead:** Use Address abstraction (Pattern 2). Load addresses from config file.

**Confidence:** HIGH

### Anti-Pattern 5: Mixing Tkinter and Pygame Event Loops
**What:** Trying to run Tkinter and Pygame simultaneously for hybrid UI.

**Why bad:** Two competing event loops. Requires complex threading or `update()` hacks that cause flicker.

**Consequences:**
- Flickering UI
- Event handling conflicts
- One framework blocks the other
- Maintenance nightmare

**Instead:** Choose one framework. If you need Tkinter controls + game-style rendering, use Tkinter Canvas with manual drawing. If you need Pygame rendering + forms, use pygame-gui or similar.

**Confidence:** HIGH (Verified in Tkinter/Pygame integration research)

## Threading Architecture

### Recommended Thread Model

**For this project's requirements, use threading (not multiprocessing):**

| Concern | Threading | Multiprocessing |
|---------|-----------|-----------------|
| Memory overhead | Low (~8MB per thread) | High (~30-50MB per process) |
| Communication | Fast (shared memory) | Slow (IPC, pickling) |
| I/O-bound tasks | Excellent | Overkill |
| CPU-bound tasks | Limited (GIL) | Excellent |
| Suitability for memory reading | **Ideal** | Unnecessary complexity |

**Confidence:** HIGH (Verified in Python threading vs multiprocessing research, 2025)

### Thread Assignment

| Thread | Component | Reason |
|--------|-----------|--------|
| **Main Thread** | Display Service (if Tkinter) OR Coordinator | Tkinter requires main thread for event loop |
| **Thread 1** | Memory Reader | I/O-bound, can block on process access |
| **Thread 2** | Logger Service | I/O-bound (disk writes) |
| **Optional: Thread 3** | Display Service (if Pygame) | Pygame can run in separate thread, but not required |

### Thread Safety Considerations

**Thread-Safe by Design:**
- Use `queue.Queue` for all inter-thread communication (thread-safe by default)
- Entity Manager state accessed only from main thread OR protected by locks

**No Locks Needed:**
- Each thread owns its resources (Memory Reader owns process handle, Logger owns file handle)
- Communication only via queues (no shared state)

**Example Threading Setup:**
```python
import threading
import queue

class Application:
    def __init__(self):
        self.entity_queue = queue.Queue(maxsize=100)
        self.log_queue = queue.Queue(maxsize=1000)
        self.display_queue = queue.Queue(maxsize=10)
        self.stop_event = threading.Event()

        self.entity_manager = EntityManager(
            self.entity_queue,
            self.log_queue,
            self.display_queue
        )

        self.memory_reader = MemoryReader(
            self.entity_queue,
            self.stop_event
        )

        self.logger = LoggerService(
            self.log_queue,
            self.stop_event
        )

    def start(self):
        # Start background threads
        self.reader_thread = threading.Thread(
            target=self.memory_reader.run,
            name="MemoryReader",
            daemon=True
        )
        self.logger_thread = threading.Thread(
            target=self.logger.run,
            name="Logger",
            daemon=True
        )

        self.reader_thread.start()
        self.logger_thread.start()

        # Run display on main thread (Tkinter requirement)
        self.display = DisplayService(self.display_queue)
        self.display.run()  # Blocks until window closed

    def stop(self):
        self.stop_event.set()
        self.reader_thread.join(timeout=2.0)
        self.logger_thread.join(timeout=2.0)
```

**Confidence:** HIGH

## Build Order and Dependencies

The architecture has clear build-order implications for phased development.

### Phase 1: Core Memory Reading (Foundational)
**Build First:** Memory Reader + Address Abstraction
**Why:** Everything depends on ability to read memory. Must prove feasibility early.
**Components:**
- Process attachment (pymem)
- Address resolution (base + offsets)
- Basic data parsing (read X/Y coordinates)
**Validation:** Can print player X/Y to console

**Dependencies:** None (foundational layer)

### Phase 2: Entity Management (Domain Model)
**Build Second:** Entity Manager
**Why:** Defines data structures and entity lifecycle. Needed before consumers.
**Components:**
- Entity registry (dict-based)
- Update logic (add/update/remove entities)
- Entity type classification
**Validation:** Tracks multiple entities, handles entity removal

**Dependencies:** Memory Reader (consumes its output)

### Phase 3: Logging (First Consumer)
**Build Third:** Logger Service
**Why:** Easier to implement than display. Provides observable output for validation.
**Components:**
- Queue consumer
- JSON/CSV writer
- File rotation (if needed)
**Validation:** Creates position log file

**Dependencies:** Entity Manager (consumes entity updates)

### Phase 4: Display (Second Consumer)
**Build Fourth:** Display Service
**Why:** Most complex component. Requires working entity data to be useful.
**Components:**
- UI framework (Tkinter/Pygame)
- Minimap renderer
- World-to-screen transformation
**Validation:** Shows entities moving in real-time

**Dependencies:** Entity Manager (consumes entity updates)

### Phase 5: Integration & Polish
**Build Last:** Configuration, error handling, shutdown coordination
**Why:** Requires all components working to test gracefully.
**Components:**
- Config file loader
- Graceful shutdown
- Error recovery (process lost, reconnect)
**Validation:** Can start/stop cleanly, handles game crashes

**Dependencies:** All previous phases

### Dependency Graph
```
Memory Reader (Phase 1)
    │
    ├──▶ Entity Manager (Phase 2)
    │        │
    │        ├──▶ Logger Service (Phase 3)
    │        │
    │        └──▶ Display Service (Phase 4)
    │
    └──▶ Config/Coordination (Phase 5, touches all)
```

## Scalability Considerations

This is a **single-game, single-user tool**. Scalability concerns are minimal, but consider:

| Concern | At 10 entities | At 100 entities | At 1000 entities |
|---------|----------------|-----------------|------------------|
| **Memory reading** | 16ms (60 Hz) | 16ms (same) | 16ms (batch read) |
| **Entity updates** | Instant | <1ms | ~5-10ms (dict lookup) |
| **Logging** | 1-2 MB/hour | 10-20 MB/hour | 100-200 MB/hour (consider rotation) |
| **Display rendering** | 60 FPS | 60 FPS | 30-45 FPS (may need culling) |

**For Imperium AO/Classic:** Expect <100 entities (player + nearby NPCs/players). Current architecture handles this with no optimization needed.

**If scaling to 1000+ entities:**
- Add spatial indexing (quadtree) for display culling
- Batch memory reads (read entity array, not individual entities)
- Rate-limit logging (log changes only, not every frame)

**Confidence:** MEDIUM (Based on general performance knowledge, not domain-specific benchmarks)

## Platform Considerations

**Windows-Only Assumptions:**
- Pymem uses Windows APIs (OpenProcess, ReadProcessMemory)
- Process names are Windows-specific ("AO.exe")

**If targeting Linux later:**
- Swap pymem for memorpy or py-mem-edit (cross-platform)
- Update process discovery (use /proc on Linux)
- Display layer is already cross-platform (Tkinter/Pygame)

**Confidence:** MEDIUM-HIGH

## Sources

### Memory Reading Architecture
- [Pymem official documentation](https://pymem.readthedocs.io/en/stable/api_pymem.html) (HIGH confidence)
- [Pymem GitHub repository](https://github.com/srounet/Pymem) (HIGH confidence)
- [ReadWriteMemory GitHub](https://github.com/vsantiago113/ReadWriteMemory) (MEDIUM confidence)
- [pygamehack PyPI](https://pypi.org/project/pygamehack/) (HIGH confidence - address abstraction pattern)
- [PyMemoryEditor PyPI](https://pypi.org/project/PyMemoryEditor/) (MEDIUM confidence)

### Architecture Patterns
- [Producer-Consumer Pattern in Python Threading](https://superfastpython.com/thread-producer-consumer-pattern-in-python/) (HIGH confidence)
- [Understanding the Producer-Consumer Pattern in Python Threading](https://python.plainenglish.io/understanding-the-producer-consumer-pattern-in-python-threading-dcd3d8c5d507) (HIGH confidence)
- [Entity Component System FAQ](https://github.com/SanderMertens/ecs-faq) (MEDIUM confidence - adapted for Python)
- [Event-Driven vs. Polling Architecture](https://www.designgurus.io/course-play/grokking-system-design-fundamentals/doc/eventdriven-vs-polling-architecture) (MEDIUM confidence)

### Display and UI
- [Tkinter and Pygame integration challenges](https://www.daniweb.com/programming/software-development/threads/271415/possible-to-get-tkinter-and-pygame-to-work-together) (MEDIUM confidence)
- [Minimap/radar implementation patterns](https://kidscancode.org/godot_recipes/4.x/ui/minimap/) (MEDIUM confidence - Godot, adapted)
- [SORT Real-Time Object Tracking](https://blog.roboflow.com/sort-explained-real-time-object-tracking-in-python/) (MEDIUM confidence)

### Logging and Data
- [Python Logging Best Practices 2026](https://www.carmatec.com/blog/python-logging-best-practices-complete-guide/) (HIGH confidence)
- [Python JSON Logger](https://github.com/madzak/python-json-logger) (HIGH confidence)
- [Structured Logging Best Practices](https://signoz.io/guides/python-logging-best-practices/) (HIGH confidence)

### Threading
- [Python Threading vs Multiprocessing](https://www.turing.com/kb/python-multiprocessing-vs-multithreading) (HIGH confidence)
- [Threading for I/O-Bound Tasks](https://towardsdatascience.com/multithreading-vs-multiprocessing-in-python-3afeb73e105f/) (HIGH confidence)

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Memory reading layer | HIGH | Pymem is well-documented, pattern is standard |
| Producer-Consumer pattern | HIGH | Standard Python threading pattern |
| Entity management | MEDIUM | Adapted from ECS research, not game-memory-specific |
| Display architecture | MEDIUM | MVC is standard, but Tkinter/Pygame integration has known issues |
| Logging format | HIGH | JSON logging is best practice in 2025/2026 sources |
| Threading choice | HIGH | Threading over multiprocessing for I/O is well-established |
| Build order | HIGH | Logical dependency analysis, matches standard practice |
| Scalability | MEDIUM | Based on general knowledge, not benchmarked for this domain |

## Open Questions for Phase-Specific Research

1. **Memory addresses for Imperium AO/Classic:** Need to discover actual base addresses and offset chains. Phase 1 research.

2. **Entity identification:** How to distinguish player vs NPC vs other players in memory? May require additional research in Phase 2.

3. **Tkinter vs Pygame decision:** Depends on display requirements (static map vs interactive). Defer to Phase 4.

4. **Memory read frequency:** Optimal polling rate may need experimentation. 60 Hz is standard assumption.

5. **Process anti-cheat:** Does Imperium AO have anti-cheat? May need to research detection avoidance if so. Not addressed in this research.
