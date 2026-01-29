# Phase 2: Player Position Tracking - Research

**Researched:** 2026-01-29
**Domain:** Game memory reading - coordinate tracking and real-time display
**Confidence:** HIGH

## Summary

This research investigates how to implement continuous player position tracking by reading X/Y coordinates from game memory and displaying them in real-time at 10-30 Hz refresh rate. The domain encompasses pointer chain resolution, floating-point memory reads, and console output patterns for live monitoring.

The standard approach uses Cheat Engine to discover coordinate addresses via pattern scanning, establishes pointer chains to handle dynamic memory allocation, then implements a Python display loop using pymem's `read_float()` method with carriage return console overwriting for smooth real-time updates.

Game coordinates are typically stored as 4-byte floats (IEEE 754 single precision) in adjacent memory locations with 4-byte offsets. Position tracking requires resolving pointer chains from a static base address plus offsets to reach the dynamic coordinate addresses, then continuously reading these values in a timed loop while handling process health and memory access errors.

**Primary recommendation:** Use Cheat Engine pointer scanning to find static pointer paths to X/Y coordinates, implement pointer chain resolution in Python with pymem's `read_int()` for dereferencing and `read_float()` for final coordinate values, display updates using carriage return (`\r`) console overwriting at configurable Hz with proper error handling.

## Standard Stack

The established libraries/tools for this domain:

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pymem | 1.0+ | Memory reading with float/double support | Industry standard for Python game hacking, provides `read_float()`, `read_double()`, pattern scanning, and pointer operations |
| Cheat Engine | 7.5+ | Address discovery and pointer scanning | De facto standard for finding memory addresses, pointer chains, and AOB patterns in games |
| psutil | 5.9+ | Process health monitoring | Already in use (Phase 1), provides `is_running()` for detecting process termination |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| struct | stdlib | Float byte conversion (if needed) | Only if manual byte parsing required; pymem handles this internally |
| time | stdlib | Refresh rate timing with `sleep()` | Core timing for 10-30 Hz update loops |
| sys | stdlib | Console output flushing | Required for `stdout.flush()` when using `\r` overwriting |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| pymem | PyMeow | PyMeow offers `read_vec2()` for coordinate pairs, but pymem is already integrated and well-documented |
| Cheat Engine | Manual pattern scanning | CE automates pointer scanning; manual approach requires deep Windows API knowledge |
| `\r` overwriting | Screen clearing (`os.system('cls')`) | Screen clearing causes flicker; `\r` provides smooth updates but requires padding for shorter strings |

**Installation:**
```bash
# Core already installed in Phase 1
# pymem and psutil are dependencies
# No additional packages needed
```

## Architecture Patterns

### Recommended Project Structure
```
src/
├── core/
│   ├── process_manager.py   # Existing - process attachment
│   ├── memory_reader.py     # Existing - add read_float, pointer chain methods
│   ├── exceptions.py        # Existing - may add CoordinateError if needed
│   └── __init__.py
├── tracking/                # NEW - coordinate tracking logic
│   ├── coordinate_reader.py # Reads X/Y from pointer chains
│   ├── display.py           # Console display with refresh rate control
│   └── __init__.py
└── main.py                  # Add position tracking mode
```

### Pattern 1: Pointer Chain Resolution
**What:** Walk a chain of pointers (base + offsets) to reach dynamic coordinate addresses
**When to use:** Always - game uses dynamic memory allocation, addresses change per session
**Example:**
```python
# Source: https://guidedhacking.com/threads/python-read-memory-process-with-baseaddress-address-offsets.13075/
def resolve_pointer_chain(reader, base_address, offsets):
    """Resolve multi-level pointer chain to final address.

    Args:
        reader: MemoryReader instance
        base_address: Static base address (module + offset)
        offsets: List of offsets to follow [0x10, 0x20, 0x30]

    Returns:
        Final resolved address
    """
    address = base_address

    # Walk all offsets except the last
    for offset in offsets[:-1]:
        address = reader.read_int(address + offset)

    # Return final address (don't dereference last offset)
    return address + offsets[-1]
```

### Pattern 2: Float Coordinate Reading
**What:** Read 4-byte IEEE 754 floats from adjacent memory locations
**When to use:** After pointer chain resolved, for actual X/Y coordinate values
**Example:**
```python
# Source: https://pymem.readthedocs.io/en/latest/api.html
def read_coordinates(reader, x_address, y_address):
    """Read X and Y coordinates as floats.

    Args:
        reader: MemoryReader instance
        x_address: Resolved address for X coordinate
        y_address: Resolved address for Y coordinate

    Returns:
        Tuple of (x, y) as floats
    """
    x = reader.pm.pm.read_float(x_address)
    y = reader.pm.pm.read_float(y_address)
    return (x, y)

# Note: Y is typically X + 4 bytes, Z is X + 8 bytes
# Source: https://wiki.cheatengine.org/index.php?title=Tutorials:Create_cheat_table_full:coordinates
```

### Pattern 3: Real-Time Console Display
**What:** Update console output in-place using carriage return without clearing screen
**When to use:** For 10-30 Hz coordinate display with minimal flicker
**Example:**
```python
# Source: https://www.pythonpool.com/carriage-return-python/
import sys
import time

def display_loop(coordinate_reader, refresh_rate=20):
    """Display coordinates continuously at specified Hz.

    Args:
        coordinate_reader: Object with get_position() method
        refresh_rate: Updates per second (10-30 Hz)
    """
    interval = 1.0 / refresh_rate

    try:
        while True:
            x, y = coordinate_reader.get_position()

            # Overwrite same line with padding to clear previous output
            # Source: https://ssojet.com/special-characters/carriage-return-r-in-python/
            output = f"X: {x:10.2f}  Y: {y:10.2f}    "
            print(output, end='\r')
            sys.stdout.flush()  # Force immediate display

            time.sleep(interval)
    except KeyboardInterrupt:
        print()  # New line on exit
```

### Pattern 4: Refresh Rate Timing
**What:** Implement configurable update frequency with sleep intervals
**When to use:** Control CPU usage while maintaining responsive display
**Example:**
```python
# Source: https://www.pythontutorials.net/blog/how-accurate-is-python-s-time-sleep/
# Note: time.sleep() has ~15.6ms resolution on Windows by default
# For 10 Hz: sleep(0.1) = 100ms - safe, accurate
# For 30 Hz: sleep(0.033) = 33ms - acceptable, slight drift possible

def calculate_sleep_interval(hz):
    """Calculate sleep interval for target refresh rate.

    Args:
        hz: Target updates per second (10-30)

    Returns:
        Sleep interval in seconds
    """
    if hz < 10 or hz > 30:
        raise ValueError("Refresh rate must be 10-30 Hz")

    return 1.0 / hz

# Windows timer resolution ~15.6ms means:
# - 10 Hz (100ms): Accurate
# - 20 Hz (50ms): Accurate
# - 30 Hz (33.3ms): Acceptable (may drift slightly)
```

### Anti-Patterns to Avoid
- **Reading coordinates separately in different loops:** Read X and Y together atomically to avoid temporal inconsistency
- **Using `os.system('cls')` for updates:** Causes screen flicker; use `\r` carriage return instead
- **Hardcoding addresses instead of pointer chains:** Addresses change every game restart; always use pointer paths
- **Not padding `\r` output:** Shorter strings leave previous characters visible; always pad with spaces
- **Skipping `stdout.flush()`:** Output may buffer and not appear immediately; flush after each print with `\r`

## Don't Hand-Roll

Problems that look simple but have existing solutions:

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Float byte parsing | Manual `struct.unpack('<f', bytes)` | `pymem.read_float(address)` | pymem handles endianness, validation, and error cases; manual parsing error-prone |
| Pointer chain walking | Recursive address resolution | Standard iterative pattern (see Pattern 1) | Community-tested, handles edge cases, easier to debug |
| Refresh rate management | Custom timing with busy-wait | `time.sleep(interval)` | OS-level sleep is efficient; busy-wait wastes CPU |
| Process health checking | Manual PID polling | Existing `ProcessManager.check_health()` | Already implemented in Phase 1 with proper error handling |
| Console clearing | ANSI escape codes or platform-specific calls | `\r` carriage return overwriting | Simpler, no platform detection needed, smoother updates |

**Key insight:** Game hacking has established patterns refined over decades. Pymem abstracts Windows API complexity (ReadProcessMemory, pointer dereferencing, type conversion). Community patterns (pointer chains, CE workflow) solve discovery problems that require deep Windows internals knowledge. Don't reinvent these wheels.

## Common Pitfalls

### Pitfall 1: Hardcoded Memory Addresses
**What goes wrong:** Addresses found in Cheat Engine don't work after game restart
**Why it happens:** Modern games use dynamic memory allocation (ASLR). Addresses change every session.
**How to avoid:** Always use pointer chains from static base (module + offset) to dynamic addresses. Verify pointer path survives game restart in Cheat Engine before implementing.
**Warning signs:** Address works once, then `MemoryReadError` after restart. Tool requires manual address updates each session.

### Pitfall 2: Wrong Data Type for Coordinates
**What goes wrong:** Reading coordinates as integers instead of floats produces garbage values
**Why it happens:** Assumption that coordinates are ints; most 3D/2D games use floats for sub-pixel precision
**How to avoid:** In Cheat Engine, scan with "Float" type. Verify value changes match actual coordinate changes (decimals). Use `pymem.read_float()` not `read_int()`.
**Warning signs:** Values are extremely large/small integers, change erratically, or show bit patterns like 0x42C80000 (hex representation of float).

### Pitfall 3: Carriage Return Without Padding
**What goes wrong:** Previous longer output leaves visible characters after shorter output overwrites it
**Why it happens:** `\r` moves cursor to start but doesn't clear the line; shorter strings don't overwrite full previous length
**How to avoid:** Always append spaces to output string to match or exceed maximum expected length. Example: `f"X: {x:10.2f}  Y: {y:10.2f}    "` with trailing spaces.
**Warning signs:** Console shows garbled text like "X: 123.45  Y: 67.89456" where old digits remain visible.

### Pitfall 4: Confusing Pointer Dereferencing with Offset Addition
**What goes wrong:** Adding offset without dereferencing pointer, or vice versa
**Why it happens:** Misunderstanding Cheat Engine notation - `[address]` means dereference, plain `address+offset` means add
**How to avoid:** In pointer chain, dereference all intermediate steps with `read_int()`, add final offset without dereferencing. Pattern: `read_int(read_int(base + off1) + off2) + finalOffset`.
**Warning signs:** `MemoryReadError` when trying to dereference final address, or reading wrong data type at intermediate steps.

### Pitfall 5: Not Flushing stdout with `\r`
**What goes wrong:** Console output doesn't update in real-time; appears to freeze or update in bursts
**Why it happens:** Python buffers stdout by default; `\r` doesn't trigger automatic flush like `\n` does
**How to avoid:** Call `sys.stdout.flush()` immediately after every `print(..., end='\r')` to force immediate display
**Warning signs:** Output appears delayed, updates in groups, or doesn't show until program exits.

### Pitfall 6: Ignoring Process Health in Tight Loop
**What goes wrong:** Tool crashes or hangs when game closes during coordinate reading
**Why it happens:** Tight display loop doesn't check if process is still alive before memory reads
**How to avoid:** Wrap memory reads in try/except for `ProcessClosedError`, or periodically call `check_health()`. Existing `MemoryReader._check_process_alive()` already handles this.
**Warning signs:** Tool crashes with Windows API errors, hangs indefinitely, or shows traceback instead of graceful exit when game closes.

### Pitfall 7: Adjacent Coordinate Addresses Assumption
**What goes wrong:** Assuming Y is always X+4, Z is X+8 without verification
**Why it happens:** Common pattern in many games, but not universal; some games use structs with padding, different orderings, or non-contiguous storage
**How to avoid:** Use Cheat Engine to find each coordinate independently first, verify they're adjacent before assuming offsets. Test by freezing values individually.
**Warning signs:** Y coordinate reads as garbage or wrong value when calculated as X+4. Coordinates don't update correctly or show unrelated values.

## Code Examples

Verified patterns from official sources:

### Adding read_float to MemoryReader
```python
# Extend existing src/core/memory_reader.py
# Source: https://pymem.readthedocs.io/en/latest/api.html

def read_float(self, address: int) -> float:
    """Read 4-byte float from memory address.

    Args:
        address: Memory address to read from

    Returns:
        Float value at the specified address

    Raises:
        ProcessClosedError: If game closed during operation
        MemoryReadError: If address is invalid or inaccessible
    """
    self._check_process_alive()

    if not isinstance(address, int):
        raise MemoryReadError(address, "Address must be an integer")

    try:
        value = self.pm.pm.read_float(address)
        return value

    except TypeError as e:
        raise MemoryReadError(address, f"Invalid address format: {e}")

    except pymem.exception.WinAPIError as e:
        raise MemoryReadError(
            address,
            f"Unable to access memory (address may be invalid or protected)"
        )

    except pymem.exception.MemoryReadError as e:
        raise MemoryReadError(address, f"Memory read failed: {e}")
```

### Pointer Chain Resolution Method
```python
# Add to src/core/memory_reader.py
# Source: https://guidedhacking.com/threads/python-read-memory-process-with-baseaddress-address-offsets.13075/

def read_pointer_chain(self, base_address: int, offsets: list[int]) -> int:
    """Resolve multi-level pointer chain to final address.

    Walks pointer chain by dereferencing each intermediate pointer
    and adding offsets, returning the final calculated address.

    Args:
        base_address: Static base address (e.g., module base + offset)
        offsets: List of offsets to walk [0x10, 0x20, 0x30]

    Returns:
        Final resolved memory address (not dereferenced)

    Raises:
        ProcessClosedError: If game closed during operation
        MemoryReadError: If any pointer in chain is invalid

    Example:
        # Pointer chain: [[base + 0x10] + 0x20] + 0x30
        address = reader.read_pointer_chain(base, [0x10, 0x20, 0x30])
        value = reader.read_float(address)
    """
    address = base_address

    # Walk chain: dereference all except last offset
    for offset in offsets[:-1]:
        address = self.read_int(address + offset)

    # Add final offset without dereferencing
    return address + offsets[-1]
```

### Console Display with Carriage Return
```python
# Example for src/tracking/display.py
# Sources:
# - https://www.pythonpool.com/carriage-return-python/
# - https://ssojet.com/special-characters/carriage-return-r-in-python/

import sys
import time

class CoordinateDisplay:
    """Handles real-time console display of player coordinates."""

    def __init__(self, coordinate_reader, refresh_hz=20):
        """Initialize display.

        Args:
            coordinate_reader: Object with get_position() returning (x, y)
            refresh_hz: Update frequency in Hz (10-30)
        """
        if refresh_hz < 10 or refresh_hz > 30:
            raise ValueError("Refresh rate must be 10-30 Hz")

        self.reader = coordinate_reader
        self.interval = 1.0 / refresh_hz

    def run(self):
        """Run continuous display loop until Ctrl+C."""
        print("Player Position Tracker (Ctrl+C to stop)")
        print("=" * 40)

        try:
            while True:
                x, y = self.reader.get_position()

                # Format with padding to overwrite previous output
                # 10 chars per number ensures clean overwrite
                output = f"X: {x:10.2f}  Y: {y:10.2f}    "
                print(output, end='\r')
                sys.stdout.flush()  # Critical for real-time updates

                time.sleep(self.interval)

        except KeyboardInterrupt:
            print()  # New line before exit
            print("\nStopped by user.")
```

### Complete Coordinate Reader Module
```python
# Example for src/tracking/coordinate_reader.py
# Combines pointer chain resolution with coordinate reading

from src.core import MemoryReader, ProcessClosedError, MemoryReadError

class CoordinateReader:
    """Reads player X/Y coordinates via pointer chain."""

    def __init__(self, memory_reader: MemoryReader,
                 base_address: int, x_offsets: list[int], y_offsets: list[int]):
        """Initialize coordinate reader with pointer chains.

        Args:
            memory_reader: Attached MemoryReader instance
            base_address: Static base address (module + offset)
            x_offsets: Pointer chain offsets for X coordinate
            y_offsets: Pointer chain offsets for Y coordinate
        """
        self.reader = memory_reader
        self.base = base_address
        self.x_offsets = x_offsets
        self.y_offsets = y_offsets

    def get_position(self) -> tuple[float, float]:
        """Read current player position.

        Returns:
            Tuple of (x, y) coordinates as floats

        Raises:
            ProcessClosedError: If game closed
            MemoryReadError: If coordinates unreadable
        """
        # Resolve pointer chains
        x_address = self.reader.read_pointer_chain(self.base, self.x_offsets)
        y_address = self.reader.read_pointer_chain(self.base, self.y_offsets)

        # Read final float values
        x = self.reader.read_float(x_address)
        y = self.reader.read_float(y_address)

        return (x, y)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Manual ReadProcessMemory via ctypes | pymem library wrapper | ~2017 | Pymem handles error cases, type conversions, reduces boilerplate significantly |
| Screen clearing with `cls`/`clear` | Carriage return `\r` overwriting | Longstanding | Smooth updates without flicker, better UX for monitoring tools |
| Hardcoded addresses | Pointer chains from static base | Became necessary with ASLR (Windows Vista+, ~2007) | Requires initial CE work but tools survive game restarts |
| Separate X/Y/Z pointer chains | Adjacent offset assumption after finding one | Community best practice | Reduces CE work, but must verify adjacency for each game |

**Deprecated/outdated:**
- **Manual struct.unpack for floats:** pymem.read_float() handles this internally with better error handling
- **Busy-wait timing loops:** time.sleep() is sufficient for 10-30 Hz, less CPU intensive
- **Global static addresses:** ASLR makes these non-viable; always use module-relative pointers

## Open Questions

Things that couldn't be fully resolved:

1. **Actual pointer chain for ImperiumClassic.exe X/Y coordinates**
   - What we know: User must use Cheat Engine to discover this; process is well-documented
   - What's unclear: Specific base module, offsets, and pointer depth for this game
   - Recommendation: Phase 2 tasks must include manual CE pointer scanning as discovery step. Document findings in code comments or config file.

2. **Optimal refresh rate for this specific game**
   - What we know: 10-30 Hz is standard; higher = smoother but more CPU, lower = choppier but efficient
   - What's unclear: What feels responsive without overhead for this use case
   - Recommendation: Default to 20 Hz (50ms), make configurable via CLI flag. User can adjust based on preference.

3. **Coordinate data type (float vs double)**
   - What we know: Most games use 4-byte floats; some older/precision-critical games use 8-byte doubles
   - What's unclear: ImperiumClassic specifically
   - Recommendation: Start with float scanning in CE; if no results, try double. Implement read_double() method alongside read_float() for flexibility.

4. **Whether X/Y are adjacent in memory**
   - What we know: Common pattern is X, Y, Z at +0, +4, +8 bytes; not universal
   - What's unclear: ImperiumClassic memory layout
   - Recommendation: Find X first in CE, check X+4 and X+8 addresses for Y/Z. If not adjacent, find Y independently with separate pointer chain.

5. **Module base for static pointer**
   - What we know: Likely ImperiumClassic.exe base, possibly a .dll if game uses external engine
   - What's unclear: Specific module name
   - Recommendation: CE shows module in pointer scan results. Use pymem.process.module_from_name() to get base address at runtime.

## Sources

### Primary (HIGH confidence)
- [pymem API documentation](https://pymem.readthedocs.io/en/latest/api.html) - read_float, read_double, read_int, pattern scanning methods
- [Cheat Engine Wiki: Creating a cheat table - Coordinates](https://wiki.cheatengine.org/index.php?title=Tutorials:Create_cheat_table_full:coordinates) - Coordinate discovery process, data types, scanning techniques
- [Python struct module documentation](https://docs.python.org/3/library/struct.html) - IEEE 754 float format, endianness handling
- [Python time.sleep() accuracy analysis](https://www.pythontutorials.net/blog/how-accurate-is-python-s-time-sleep/) - Windows timer resolution ~15.6ms, timing limitations
- [GuidedHacking: Python Read memory process with baseAddress + offsets](https://guidedhacking.com/threads/python-read-memory-process-with-baseaddress-address-offsets.13075/) - Pointer chain resolution pattern

### Secondary (MEDIUM confidence)
- [Pymem GitHub repository](https://github.com/srounet/Pymem) - Installation, community examples
- [Carriage return (\r) in Python - Python Pool](https://www.pythonpool.com/carriage-return-python/) - Console overwriting technique, stdout.flush() requirement
- [How Accurate is Python's time.sleep()?](https://www.pythontutorials.net/blog/how-accurate-is-python-s-time-sleep/) - Verified platform-specific timing behavior
- [GuidedHacking: Pointer Chain Tutorials](https://guidedhacking.com/threads/finddmaaddy-c-multilevel-pointer-function.6292/) - Multi-level pointer concepts, base + offset patterns
- [Cheat Engine Help File: Pointer scan](https://wiki.cheatengine.org/index.php?title=Help_File:Pointer_scan) - Official CE pointer scanning documentation

### Tertiary (LOW confidence)
- [Game Hacking 101: Memory Manipulation](https://aydinnyunus.github.io/2026/01/03/game-hacking-101-memory-manipulation/) - Recent (Jan 2026) blog on static vs dynamic addresses, general concepts
- [How Python is Used in Game Hacking](https://www.pythoncentral.io/how-python-is-used-in-game-hacking-a-beginners-guide/) - Ecosystem overview, pymem usage patterns
- Community forum posts on coordinate finding - Various techniques, game-specific experiences

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - pymem API documented, CE is industry standard, patterns verified across multiple sources
- Architecture: HIGH - Pointer chain resolution is well-established pattern, console display techniques verified in official Python docs
- Pitfalls: HIGH - Common mistakes documented in CE wiki, game hacking forums, and pymem exception documentation

**Research date:** 2026-01-29
**Valid until:** 2026-02-28 (30 days) - Stack is stable, pymem mature, patterns longstanding. Verify pymem version for any breaking changes.
