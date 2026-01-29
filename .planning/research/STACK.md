# Technology Stack

**Project:** Python Memory Reader for Imperium AO/Classic
**Researched:** 2026-01-29
**Confidence:** MEDIUM (Core libraries verified with official docs; anti-cheat mitigation requires project-specific validation)

## Recommended Stack

### Core Memory Manipulation

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **Pymem** | 1.14.0 | Process memory read/write | Most actively maintained Python memory library (Oct 2024 release). Native Windows support for 32/64-bit processes. Clean API with optional speedups via `pymem[speed]`. 360 GitHub stars, active Discord community. | HIGH |
| **Python** | 3.10-3.12 | Runtime | Pymem requires >=3.8, <4.0. Use 3.10+ for modern type hints and performance improvements. 3.12 offers best performance. | HIGH |
| **pyfasm** | Latest | x86 assembly wrapper | Required dependency for Pymem. Wraps Flat Assembler for runtime assembly. Only supports x86 (sufficient for game memory work). | MEDIUM |

### Pattern Scanning & Performance

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **NumPy** | 2.3+ | Fast byte pattern scanning | Vectorized operations 162x faster than pure Python for array operations. Essential for scanning large memory regions efficiently. Use `np.memmap` for memory-efficient scanning. Version 2.x series current as of mid-2025. | HIGH |
| **Custom C++ Scanner** (optional) | N/A | Ultra-fast pattern scanning | Python's GIL limits single-threaded scanning performance. For production, consider C++ DLL with exported functions called from Python for multi-gigabyte/sec scan rates. Only if NumPy proves insufficient. | MEDIUM |

### GUI & Overlay

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **Dear PyGui** | Latest | Visual overlay and data display | GPU-accelerated GUI framework. Benchmarks show 90 FPS on 4K multi-monitor vs 20 FPS for Tkinter. Modern immediate-mode paradigm ideal for real-time data visualization. **Warning:** Transparent clickthrough overlays not yet officially supported (requested feature as of 2025). | MEDIUM |
| **overlayGUI** (alternative) | Latest | Transparent game overlay | Windows-only Python package for clickable transparent overlays. Use if Dear PyGui transparency proves blocking. Less performant than Dear PyGui but has working transparency. | LOW |
| **PyOpenGL + GLFW** (alternative) | Latest | Custom OpenGL overlay | Universal external overlay approach. More complex but proven in game hacking community. Use if GUI frameworks fail to meet transparency requirements. | MEDIUM |

### Logging & Data Export

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **structlog** | 25.5.0 | Structured logging | Fast structured logging with JSON output. Released Oct 2025. Simple API, powerful features. Ideal for position data logging with timestamps. | HIGH |
| **loguru** | Latest | Alternative logging | 15k+ GitHub stars. Simpler than structlog, 50k logs/sec with JSON on Raspberry Pi 5. Use if structlog feels too complex. | HIGH |

### Windows API Access

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **ctypes** | stdlib | Low-level Windows API | Standard library. Pymem built on ctypes. No extra dependencies. Use for any API calls Pymem doesn't wrap. | HIGH |
| **pywin32-ctypes** | 0.2.3 | Windows API reimplementation | Pure Python reimplementation of pywin32 using ctypes/cffi. 1.5M weekly downloads. Tested on Python 3.8-3.11. Use if you need Windows API beyond ctypes stdlib. Safe, no compiler required. | MEDIUM |

## Alternatives Considered

| Category | Recommended | Alternative | Why Not | Confidence |
|----------|-------------|-------------|---------|------------|
| Memory Library | Pymem | PyMemoryEditor | PyMemoryEditor (v1.6.0, Jan 2026) includes tkinter GUI similar to Cheat Engine. More batteries-included but heavier. Pymem is cleaner library with better docs. | MEDIUM |
| Memory Library | Pymem | ReadWriteMemory | PyPI page broken (JavaScript error). Cannot verify current status. Community consensus favors Pymem. | LOW |
| Memory Library | Pymem | memorpy | Cross-platform but **minimally maintained**. No releases published, unclear last update. 781 stars but appears stagnant. Pymem is better maintained. | MEDIUM |
| Memory Library | Pymem | pygamehack | Last release Aug 2021 (v1.0.11). 3+ years without update. Dependency-free design appealing but maintenance concerns. | MEDIUM |
| GUI Framework | Dear PyGui | PyQt | PyQt is enterprise-grade with rich widgets, Qt Designer, commercial license for non-OSS. Overkill for overlay tool. Steep learning curve. Slower than Dear PyGui for real-time updates. | HIGH |
| GUI Framework | Dear PyGui | Tkinter | Bundled with Python, beginner-friendly. Benchmarks show 20 FPS on multi-monitor 4K vs 90 FPS for Dear PyGui. Inadequate for real-time position overlay. | HIGH |
| Logging | structlog | loguru | Both excellent. Structlog more powerful, loguru simpler. Choose based on complexity needs. Performance similar (both 50k+ logs/sec). | HIGH |

## Anti-Cheat Detection Considerations

**Risk Level:** MEDIUM-HIGH for online games with active anti-cheat

### Detection Vectors (2025)

Modern anti-cheat systems (as of 2025) employ:

1. **Kernel-mode drivers** - Detect external process handles, memory reads via kernel callbacks
2. **Process scanning** - Enumerate running processes, detect known cheat tool names
3. **Memory integrity checks** - Hash-based verification of runtime memory, detect tampering
4. **Behavioral analysis** - Server-side pattern detection (superhuman reaction times, statistical anomalies)
5. **Debugger detection** - Timing checks, hidden thread detection, anti-debugging techniques

### Mitigation Strategies

| Strategy | Technique | Confidence |
|----------|-----------|------------|
| **External memory reading** | Pymem operates externally (no injection). Lower detection risk than DLL injection. Still creates suspicious process handles. | MEDIUM |
| **Minimize scanning frequency** | Scan only what you need, when you need it. Reduce memory access patterns. | HIGH |
| **Avoid pattern signatures** | Don't use known cheat library names in process/file names. Rename Python executable, obfuscate script names. | MEDIUM |
| **Read-only approach** | Do NOT write to game memory. Reading harder to detect than writing. This project only reads positions (good). | HIGH |
| **Server-side validation** | Remember: even if client-side undetected, abnormal behavior data (perfect tracking) may trigger server-side flags. | HIGH |

**For Argentum Online specifically:** Research whether Imperium AO/Classic has active anti-cheat. Older games often lack modern protection. Test cautiously.

**Confidence:** LOW (Anti-cheat specifics require per-game validation)

## Installation

```bash
# Create virtual environment (recommended)
python -m venv venv
venv\Scripts\activate  # Windows

# Core dependencies
pip install pymem[speed]  # Includes pyfasm, optional speedups
pip install numpy>=2.3.0
pip install structlog>=25.5.0

# GUI - Choose one
pip install dearpygui  # Recommended for performance
# OR
pip install overlayGUI  # If transparency blocking
# OR
pip install PyOpenGL glfw  # If custom OpenGL needed

# Optional Windows API utilities
pip install pywin32-ctypes  # If needed beyond ctypes stdlib

# Development
pip install pytest  # Testing
pip install black  # Code formatting
pip install mypy   # Type checking
```

## Architecture Notes

**Recommended structure:**
```
memory_reader/
  core/
    process.py      # Pymem wrapper, process management
    scanner.py      # NumPy-based pattern scanning
    entities.py     # Entity classes (Player, NPC)
  gui/
    overlay.py      # Dear PyGui overlay window
    display.py      # Position visualization
  logging/
    logger.py       # structlog configuration
    export.py       # Data export utilities
  main.py          # Entry point
  config.py        # Offsets, patterns, settings
```

**Phase 1 stack (MVP):**
- Pymem for memory access
- NumPy for scanning
- structlog for logging
- Print to console (defer GUI)

**Phase 2 stack (GUI):**
- Add Dear PyGui for overlay
- OR PyOpenGL if transparency required

## Known Limitations

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| **Python GIL** | Single-threaded pattern scanning slower than C++ | Use NumPy vectorization; consider C++ DLL for production |
| **Dear PyGui transparency** | Transparent clickthrough not officially supported (2025) | Use overlayGUI or PyOpenGL; monitor GitHub issue #2528 |
| **Pymem x86 only** | pyfasm (Pymem dependency) only supports x86 | Sufficient for game memory work; not a blocker |
| **Windows-only** | Pymem, overlayGUI, most game memory tools Windows-specific | Expected for Windows game hacking; not a limitation for this project |
| **Anti-cheat risk** | External memory reading may trigger detection | Read-only approach, minimal access pattern, test cautiously |

## Stack Decision Summary

**Memory:** Pymem (actively maintained, best docs, clean API)
**Performance:** NumPy for vectorized scanning (162x speedup)
**GUI:** Dear PyGui (90 FPS performance) with fallback to overlayGUI or PyOpenGL for transparency
**Logging:** structlog (recent release, powerful, JSON output)
**API Access:** ctypes stdlib + pywin32-ctypes if needed

**Overall confidence:** MEDIUM
- Core stack (Pymem, NumPy, structlog) is HIGH confidence - verified, maintained, current
- GUI transparency is MEDIUM confidence - feature limitations, may need fallback
- Anti-cheat mitigation is LOW confidence - requires game-specific research

## Sources

**Memory Libraries:**
- [Pymem PyPI](https://pypi.org/project/Pymem/) - Official package page
- [Pymem GitHub](https://github.com/srounet/Pymem) - Source and documentation
- [PyMemoryEditor PyPI](https://pypi.org/project/PyMemoryEditor/) - Alternative library
- [memorpy GitHub](https://github.com/n1nj4sec/memorpy) - Cross-platform alternative
- [pygamehack PyPI](https://pypi.org/project/pygamehack/) - Older alternative
- [Python Central: Game Hacking Guide](https://www.pythoncentral.io/how-python-is-used-in-game-hacking-a-beginners-guide/)
- [Guided Hacking: Python Memory Guide](https://guidedhacking.com/threads/guide-to-learning-python-game-hacking.13506/)

**Pattern Scanning:**
- [Guided Hacking: Fast Pattern Scanning](https://guidedhacking.com/threads/lightning-fast-pattern-scanning-in-python-as-fast-as-ce.16176/)
- [wmempy PyPI](https://pypi.org/project/wmempy/) - Memory scanner with pattern support
- [Game Hacking Academy: Pattern Scanner](https://gamehacking.academy/pages/7/02/)

**NumPy Performance:**
- [Medium: NumPy Best Practices 2025](https://medium.com/@mahithagoud04/efficient-python-with-numpy-best-practices-for-array-operations-e0045b754d5a)
- [Medium: High-Performance NumPy](https://medium.com/@putnalasridhar/high-performance-python-with-numpy-arrays-operations-and-advanced-techniques-043173a05627)

**GUI Frameworks:**
- [PythonGUIs: Best GUI 2026](https://www.pythonguis.com/faq/which-python-gui-library/)
- [PythonGUIs: PyQt vs Tkinter](https://www.pythonguis.com/faq/pyqt-vs-tkinter/)
- [Slant: Dear PyGui Alternatives](https://www.slant.co/options/39965/alternatives/~dear-pygui-alternatives)
- [Guided Hacking: OpenGL Overlay Python](https://guidedhacking.com/threads/fullscreen-opengl-overlay-with-python-ogl-glfw.16296/)
- [overlayGUI GitHub](https://github.com/ethanedits/overlayGUI)
- [Dear PyGui GitHub Issue #2528](https://github.com/hoffstadt/DearPyGui/issues/2528) - Transparency feature request

**Logging:**
- [structlog GitHub](https://github.com/hynek/structlog) - Latest version 25.5.0 (Oct 2025)
- [loguru GitHub](https://github.com/Delgan/loguru)
- [Better Stack: Python Logging Libraries](https://betterstack.com/community/guides/logging/best-python-logging-libraries/)
- [Highlight.io: 5 Best Python Logging](https://www.highlight.io/blog/5-best-python-logging-libraries)

**Windows API:**
- [pywin32-ctypes PyPI](https://pypi.org/project/pywin32-ctypes/)
- [pywin32-ctypes GitHub](https://github.com/enthought/pywin32-ctypes)

**Anti-Cheat:**
- [Medium: Securing Game Code 2025](https://medium.com/@lzysoul/securing-game-code-in-2025-modern-anti-cheat-techniques-and-best-practices-e2e0f6f14173)
- [Medium: Anti-Cheat Gaming Jan 2026](https://medium.com/@iramjack8/anti-cheat-in-gaming-24fc18b7676b)
- [CanuteTheGreat: Cheating Analysis](https://blog.canutethegreat.com/index.php/2025/10/27/technical-analysis-of-cheating-in-video-games-methods-detection-and-countermeasures/)
- [Toolify: AI vs Game Hackers 2025](https://www.toolify.ai/ai-news/anticheat-tech-ai-vs-game-hackers-in-2025-3576356)
