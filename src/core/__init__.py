"""Core module for process management and memory reading operations.

This module provides the foundational components for attaching to game processes
and reading memory with proper error handling.
"""

from .process_manager import ProcessManager
from .memory_reader import MemoryReader
from .exceptions import (
    TrackerError,
    ProcessNotFoundError,
    AccessDeniedError,
    ProcessClosedError,
    MemoryReadError,
)

__all__ = [
    "ProcessManager",
    "MemoryReader",
    "TrackerError",
    "ProcessNotFoundError",
    "AccessDeniedError",
    "ProcessClosedError",
    "MemoryReadError",
]
