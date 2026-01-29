# Phase 1: Core Memory Reading - Research

**Researched:** 2026-01-29
**Domain:** Windows process memory manipulation with Python
**Confidence:** HIGH

## Summary

Python has a mature ecosystem for Windows process memory reading, with Pymem as the clear standard library. Pymem wraps Windows API functions (OpenProcess, ReadProcessMemory) through ctypes, providing a clean Python interface with automatic error handling and support for both 32-bit and 64-bit processes.

The standard approach involves: (1) opening a process handle by name using Pymem's process_from_name capability, (2) reading memory at specific addresses with type-specific methods (read_int, read_bytes), and (3) handling WinAPIError exceptions for robust error reporting. The library handles the complexity of Windows API calls including proper permission flags (PROCESS_VM_READ, PROCESS_QUERY_INFORMATION) and error checking.

Critical architecture consideration: Python interpreter bitness must match target process bitness (32-bit Python for 32-bit processes, 64-bit Python for 64-bit processes). This is a hard limitation of Windows memory access. Administrator privileges are required for reading memory of processes owned by other users or system processes.

**Primary recommendation:** Use Pymem 1.x as the core library, verify game architecture (32-bit vs 64-bit) before implementation, and implement comprehensive error handling for process not found, access denied, and memory read failures.

## Standard Stack

The established libraries/tools for this domain:

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Pymem | 1.x (latest: 1.14.0+) | Windows process memory manipulation | Most actively maintained, clean API, handles 32/64-bit, strong error handling, large community |
| ctypes | stdlib | Foreign function interface | Built into Python, used internally by Pymem for Windows API calls |
| psutil | 5.x+ | Process enumeration and info | Cross-platform, reliable process discovery, widely used for process management |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pyuac | latest | UAC elevation prompts | If needing to elevate privileges at runtime (not recommended for normal use) |
| pywin32 | build 227+ | Direct Win32 API access | Only if Pymem insufficient (rare); added ReadProcessMemory in build 227 |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Pymem | ReadWriteMemory | Less maintained, similar API, no significant advantage |
| Pymem | PyMemoryEditor | Includes GUI scanner (unnecessary complexity), supports multiple platforms (not needed) |
| Pymem | memorpy | Cross-platform but less Windows-optimized, older codebase |
| Pymem | Raw ctypes | More control but requires implementing all error handling, permissions, and API wrapper logic manually |

**Installation:**
```bash
pip install pymem
pip install psutil
```

**Optional performance enhancement:**
```bash
pip install pymem[speed]
```

## Architecture Patterns

### Recommended Project Structure
```
src/
├── core/
│   ├── memory_reader.py    # Memory reading abstraction
│   ├── process_manager.py  # Process attachment/discovery
│   └── exceptions.py       # Custom exception types
├── utils/
│   └── validation.py       # Address validation, error checks
└── main.py                 # Entry point
```

### Pattern 1: Process Attachment with Validation
**What:** Safely attach to a process by name with comprehensive error handling
**When to use:** Every time you need to open a process handle
**Example:**
```python
# Source: https://pymem.readthedocs.io/en/latest/quickstart.html
# Verified from: https://pymem.readthedocs.io/en/stable/api_pymem.html
import pymem
import pymem.exception

class ProcessManager:
    def __init__(self, process_name: str):
        self.process_name = process_name
        self.pm = None

    def attach(self) -> bool:
        """Attach to process by name. Returns True if successful."""
        try:
            # Pymem opens with debug mode flags automatically
            self.pm = pymem.Pymem(self.process_name)
            return True
        except pymem.exception.ProcessNotFound:
            print(f"Process '{self.process_name}' not found. Is the game running?")
            return False
        except pymem.exception.CouldNotOpenProcess:
            print(f"Access denied. Try running as administrator.")
            return False
        except Exception as e:
            print(f"Unexpected error attaching to process: {e}")
            return False

    def is_attached(self) -> bool:
        """Check if process handle is valid."""
        return self.pm is not None
```

### Pattern 2: Safe Memory Reading with Type Checking
**What:** Read integer values from memory with validation and error handling
**When to use:** All memory read operations
**Example:**
```python
# Source: https://pymem.readthedocs.io/en/stable/api_pymem_memory.html
# Implementation verified: https://pymem.readthedocs.io/en/latest/_modules/pymem/memory.html
import pymem.exception

class MemoryReader:
    def __init__(self, process_manager):
        self.pm = process_manager.pm

    def read_int(self, address: int) -> int | None:
        """Read 4-byte integer from memory address.

        Returns None if read fails (address invalid/inaccessible).
        """
        try:
            # Validates address is integer, raises TypeError if not
            value = self.pm.read_int(address)
            return value
        except TypeError:
            print(f"Invalid address: {hex(address)} is not a valid integer")
            return None
        except pymem.exception.WinAPIError as e:
            # ReadProcessMemory failed - address inaccessible or process closed
            print(f"Memory read failed at {hex(address)}: {e}")
            return None
        except pymem.exception.MemoryReadError as e:
            print(f"Could not read memory at {hex(address)}: {e}")
            return None

    def read_bytes(self, address: int, size: int) -> bytes | None:
        """Read raw bytes from memory address."""
        try:
            return self.pm.read_bytes(address, size)
        except (TypeError, pymem.exception.WinAPIError) as e:
            print(f"Failed to read {size} bytes at {hex(address)}: {e}")
            return None
```

### Pattern 3: Process Health Monitoring
**What:** Detect when process closes during operation
**When to use:** Long-running memory reading operations
**Example:**
```python
# Source: Best practices from https://nullprogram.com/blog/2016/09/03/
# and https://tbhaxor.com/reading-and-writing-into-processs-memory/
import psutil

class ProcessHealthMonitor:
    def __init__(self, process_manager):
        self.pm = process_manager.pm
        self.pid = self.pm.process_id

    def is_process_running(self) -> bool:
        """Check if the attached process is still running."""
        try:
            process = psutil.Process(self.pid)
            return process.is_running()
        except psutil.NoSuchProcess:
            return False

    def verify_or_reattach(self, process_name: str) -> bool:
        """Check health and attempt reattach if process restarted."""
        if self.is_process_running():
            return True

        print(f"Process closed. Attempting to reattach...")
        try:
            self.pm = pymem.Pymem(process_name)
            self.pid = self.pm.process_id
            return True
        except:
            return False
```

### Anti-Patterns to Avoid
- **Ignoring process architecture**: Don't assume 32-bit or 64-bit. Always verify and match Python interpreter bitness to target process bitness.
- **Swallowing exceptions silently**: Memory read failures indicate real problems (access denied, invalid address, process closed). Log them clearly.
- **Reading without validation**: Always validate address format before reading. TypeError from Pymem means address wasn't an integer.
- **No process health checks**: Process can close at any time. Check periodically in long-running operations.
- **Hardcoding addresses**: Memory addresses change between game restarts. Use Cheat Engine pointer scanning to find stable pointers.

## Don't Hand-Roll

Problems that look simple but have existing solutions:

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Finding process by name | Custom process enumeration loop | Pymem(process_name) or psutil.process_iter() | Handles race conditions, encoding issues, partial matches, access permissions |
| Reading process memory | Direct ctypes + ReadProcessMemory | Pymem.read_int(), read_bytes() | Handles buffer management, error codes, GetLastError, permission flags automatically |
| Process permission handling | Manual OpenProcess with flags | Pymem (opens with debug flags) | Sets PROCESS_VM_READ, PROCESS_QUERY_INFORMATION correctly |
| Error code translation | Manual GetLastError + lookup | Pymem exception types | WinAPIError includes error code and description |
| 32/64-bit detection | Manual checks | Pymem handles transparently (but requires matching Python) | Process architecture detection built-in |
| Administrator elevation | Custom UAC triggers | Run from elevated prompt OR use pyuac if dynamic | UAC bypass attempts are security anti-patterns |

**Key insight:** Windows process memory APIs have many edge cases (partial reads, race conditions, permission inheritance, memory protection flags). Pymem has solved these through years of community use and bug reports. Custom implementations will rediscover these issues slowly and painfully.

## Common Pitfalls

### Pitfall 1: Architecture Mismatch
**What goes wrong:** Reading fails with access denied or invalid handle errors despite correct permissions
**Why it happens:** 32-bit Python cannot read 64-bit process memory (and vice versa) due to Windows memory isolation. This is a hard OS limitation.
**How to avoid:**
- Verify game architecture (Task Manager → Details → right-click columns → Platform)
- Match Python architecture to game (use `python` for 32-bit, `py -3-64` or specific 64-bit installation for 64-bit games)
- Document required architecture in README
**Warning signs:**
- OpenProcess succeeds but ReadProcessMemory always fails
- Error codes 5 (Access Denied) or 299 (Partial Copy) on valid addresses
- Works on some machines but not others (different Python installations)

### Pitfall 2: Administrator Privileges Not Granted
**What goes wrong:** Process attachment fails with "Access Denied" even when process exists
**Why it happens:** User-mode processes need administrator privileges to read memory of processes owned by other users or running with higher integrity levels
**How to avoid:**
- Run Python script from Administrator command prompt/terminal
- For production: Add manifest requesting administrator rights OR use pyuac to prompt at runtime
- Document privilege requirements clearly in error messages
**Warning signs:**
- CouldNotOpenProcess exception
- Process found by name but attachment fails
- Works when running IDE as administrator, fails otherwise

### Pitfall 3: Hardcoded Memory Addresses
**What goes wrong:** Addresses that worked during development fail after game restart or on different machines
**Why it happens:** ASLR (Address Space Layout Randomization) changes base addresses. Dynamic allocations change on every run. Imperium AO likely uses dynamic memory.
**How to avoid:**
- Use Cheat Engine pointer scanning to find stable pointer paths
- Store offset patterns, not absolute addresses
- Re-scan addresses on each tool start if necessary
**Warning signs:**
- Tool works once, then fails after game restart
- Different values read than expected (reading wrong memory region)
- Works on your machine but not others

### Pitfall 4: No Process Lifecycle Handling
**What goes wrong:** Tool crashes or hangs when game closes during operation
**Why it happens:** Process handle becomes invalid when process exits. ReadProcessMemory fails but error isn't caught.
**How to avoid:**
- Wrap all memory reads in try/except for WinAPIError
- Periodically check process health with psutil.Process.is_running()
- Detect process close and show clear error: "Game closed. Please restart game and tool."
**Warning signs:**
- Unhandled exceptions in long-running operations
- Tool freezes instead of reporting error
- Crash dump shows invalid handle error

### Pitfall 5: Invalid Memory Addresses
**What goes wrong:** ReadProcessMemory fails with access violation errors
**Why it happens:** Address might be unallocated, protected, or paged out. Not all memory in process space is readable.
**How to avoid:**
- Catch WinAPIError and handle gracefully (skip address or report error)
- Validate addresses are within reasonable ranges before reading
- Use Cheat Engine to verify address is readable before implementing
**Warning signs:**
- Intermittent read failures on "known good" addresses
- Error code 998 (Invalid access to memory location)
- Different success rates on different memory addresses

## Code Examples

Verified patterns from official sources:

### Complete Process Attachment and Reading Workflow
```python
# Verified from: https://pymem.readthedocs.io/en/latest/quickstart.html
# API reference: https://pymem.readthedocs.io/en/stable/api_pymem.html
import pymem
import pymem.exception
import psutil
import time

class ImperiumMemoryReader:
    """Attaches to Imperium AO process and reads integer values."""

    def __init__(self, process_name: str = "ImperiumAO.exe"):
        self.process_name = process_name
        self.pm = None
        self.is_attached = False

    def attach(self) -> bool:
        """Attach to game process. Returns True if successful."""
        try:
            # Pymem automatically opens with PROCESS_VM_READ | PROCESS_QUERY_INFORMATION
            self.pm = pymem.Pymem(self.process_name, exact_match=True, ignore_case=True)
            self.is_attached = True
            print(f"Successfully attached to {self.process_name} (PID: {self.pm.process_id})")
            return True

        except pymem.exception.ProcessNotFound:
            print(f"ERROR: {self.process_name} not running.")
            print("Please start Imperium AO/Classic and try again.")
            return False

        except pymem.exception.CouldNotOpenProcess:
            print(f"ERROR: Access denied to {self.process_name}.")
            print("Try running this tool as Administrator.")
            return False

        except Exception as e:
            print(f"ERROR: Unexpected error attaching to process: {e}")
            return False

    def read_value(self, address: int, description: str = "") -> int | None:
        """Read integer from memory address with error handling."""
        if not self.is_attached:
            print("ERROR: Not attached to process. Call attach() first.")
            return None

        # Verify process still running
        try:
            process = psutil.Process(self.pm.process_id)
            if not process.is_running():
                print(f"ERROR: {self.process_name} closed during operation.")
                self.is_attached = False
                return None
        except psutil.NoSuchProcess:
            print(f"ERROR: {self.process_name} closed during operation.")
            self.is_attached = False
            return None

        # Read memory
        try:
            value = self.pm.read_int(address)
            if description:
                print(f"{description}: {value} (at {hex(address)})")
            return value

        except TypeError:
            print(f"ERROR: Invalid address format: {address}")
            return None

        except pymem.exception.WinAPIError as e:
            print(f"ERROR: Cannot read memory at {hex(address)}: {e}")
            print("Address may be invalid, protected, or game has closed.")
            return None

    def close(self):
        """Clean up resources."""
        if self.pm:
            # Pymem handles cleanup automatically, but good practice
            self.pm = None
            self.is_attached = False

# Usage example
if __name__ == "__main__":
    reader = ImperiumMemoryReader("ImperiumAO.exe")

    if reader.attach():
        # Example addresses (to be determined with Cheat Engine)
        HEALTH_ADDRESS = 0x12345678  # Placeholder - use real address
        MANA_ADDRESS = 0x12345680    # Placeholder - use real address

        try:
            while True:
                health = reader.read_value(HEALTH_ADDRESS, "Health")
                mana = reader.read_value(MANA_ADDRESS, "Mana")

                if health is None or mana is None:
                    print("Failed to read values. Exiting.")
                    break

                time.sleep(1)  # Read every second

        except KeyboardInterrupt:
            print("\nStopped by user.")
        finally:
            reader.close()
    else:
        print("Failed to attach. Exiting.")
```

### Error Handling Pattern Reference
```python
# Source: https://pymem.readthedocs.io/en/latest/_modules/pymem/memory.html
# Shows internal error handling pattern used by Pymem

# Pymem's internal pattern (for reference):
# 1. SetLastError(0) - clear error state
# 2. Call ReadProcessMemory
# 3. Check return value == 0 (failure)
# 4. GetLastError() and raise WinAPIError(error_code)

# Your code should catch these exceptions:
import pymem.exception

try:
    value = pm.read_int(address)
except TypeError:
    # Address wasn't an integer
    pass
except pymem.exception.WinAPIError as e:
    # ReadProcessMemory failed - check e.error_code
    # Common codes:
    #   5 = Access Denied (permissions or architecture mismatch)
    #   299 = Partial Copy (address partially inaccessible)
    #   998 = Invalid access to memory location
    pass
except pymem.exception.MemoryReadError:
    # General memory read failure
    pass
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| PyWin32 without ReadProcessMemory | PyWin32 build 227+ includes ReadProcessMemory | Build 227 (2019+) | Can use pywin32 directly, but Pymem still easier |
| Manual ctypes wrapper code | Use Pymem library | Pymem stable 2018+ | 90% less boilerplate, automatic error handling |
| Cross-process with msl-loadlib | Match Python architecture to target | Always required | No workaround for 32/64 mismatch - fundamental Windows limitation |
| String-based process search | psutil.process_iter() with filtering | psutil 5.0+ (2017) | More reliable, handles encoding, supports filtering by attributes |

**Deprecated/outdated:**
- **memorpy**: Last updated 2016, doesn't support Python 3.9+, use Pymem instead
- **Manual UAC bypass techniques**: Security patches closed most bypasses, use proper elevation with pyuac or manifest
- **win32process without ReadProcessMemory**: Old builds lacked this function, update to build 227+ if using pywin32

## Open Questions

Things that couldn't be fully resolved:

1. **Imperium AO anti-cheat status**
   - What we know: User mentioned "CE Nameless plugin for anti-detection" in prior decisions, suggesting anti-cheat exists
   - What's unclear: Severity of anti-cheat, whether read-only memory access triggers bans, community stance
   - Recommendation: This is pre-development research requirement from STATE.md. Must verify before development begins. Test with disposable account first or research game forums/Discord for community stance.

2. **Game architecture (32-bit vs 64-bit)**
   - What we know: User specified "Imperium AO/Classic" - Classic games often 32-bit, modern remakes often 64-bit
   - What's unclear: Which specific executable, whether multiple versions exist
   - Recommendation: Verify with Task Manager → Details → Platform column when game is running. Document in README. May need to support both architectures.

3. **Stable memory addresses availability**
   - What we know: Dynamic games require pointer scanning (Cheat Engine), not direct addresses
   - What's unclear: Whether Imperium AO uses ASLR, whether base addresses are stable, complexity of pointer chains
   - Recommendation: Phase 1 can use temporary hardcoded addresses for development. Phase 2 should implement pointer scanning or dynamic address discovery.

4. **CE Nameless plugin necessity**
   - What we know: User mentioned it for anti-detection
   - What's unclear: Whether read-only operations (Phase 1) need anti-detection, or if this is for later phases
   - Recommendation: Phase 1 is read-only user-mode operations, less detectable than injection. Test without Nameless first. May be needed for later phases involving memory writing or code injection.

## Sources

### Primary (HIGH confidence)
- Pymem official documentation - https://pymem.readthedocs.io/en/latest/
- Pymem GitHub repository - https://github.com/srounet/Pymem
- Pymem API reference - https://pymem.readthedocs.io/en/stable/api_pymem.html
- Microsoft ReadProcessMemory docs - https://learn.microsoft.com/en-us/windows/win32/api/memoryapi/nf-memoryapi-readprocessmemory
- Pymem source code - https://pymem.readthedocs.io/en/latest/_modules/pymem/memory.html

### Secondary (MEDIUM confidence)
- [How to Read and Write Other Process Memory](https://nullprogram.com/blog/2016/09/03/) - Verified Windows API patterns
- [Reading and Writing into Process's Memory](https://tbhaxor.com/reading-and-writing-into-processs-memory/) - Best practices guide
- [Cheat Engine Pointer Scan documentation](https://wiki.cheatengine.org/index.php?title=Help_File:Pointer_scan) - Official CE documentation
- [Python Get Process by Name guide](https://superfastpython.com/get-process-by-name-in-python/) - psutil usage patterns
- [Python process enumeration techniques](https://www.geeksforgeeks.org/python/python-get-list-of-running-processes/) - Multiple approaches verified

### Secondary (MEDIUM confidence) - 32-bit/64-bit
- [MSL-LoadLib cross-architecture documentation](https://msl-loadlib.readthedocs.io/en/stable/tutorials_cpp.html) - Explains Windows architecture limitations
- [PyMemoryEditor multi-platform support](https://github.com/JeanExtreme002/PyMemoryEditor) - Verified architecture requirements

### Tertiary (LOW confidence - community knowledge, needs validation)
- Various game memory reading forum discussions (guidedhacking.com, fearlessrevolution.com) - General patterns match verified sources
- UAC elevation techniques (DZone, Medium articles) - Security landscape changes rapidly, verify before use

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - Pymem is well-documented, actively maintained (last commit Jan 2026), large community, official docs verified
- Architecture: HIGH - 32/64-bit limitation is fundamental Windows behavior, verified across multiple authoritative sources
- Pitfalls: HIGH - Error patterns verified from official Pymem source code and Microsoft documentation
- Anti-cheat considerations: LOW - Game-specific, requires manual verification before development

**Research date:** 2026-01-29
**Valid until:** 2026-04-29 (90 days - Pymem is stable, Windows APIs don't change frequently)

**Notes for planner:**
- Phase 1 can proceed with Pymem for core functionality
- Architecture verification (32 vs 64-bit) is a prerequisite task before coding
- Error handling patterns are well-established and should be implemented from start
- Anti-cheat investigation is marked in STATE.md as pre-development research but doesn't block Phase 1 implementation (read-only operations lower risk)
- Pointer scanning (Cheat Engine) is mentioned but not strictly required for Phase 1 - can use temporary hardcoded addresses for initial development/testing
