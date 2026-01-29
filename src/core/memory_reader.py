"""Memory reading functionality for reading values from game process memory.

This module provides the MemoryReader class which handles:
- Reading integer values from memory addresses
- Reading raw bytes from memory addresses
- Process health validation before reads
- Proper error handling and exception translation
"""

import pymem.exception
from typing import Optional

from .process_manager import ProcessManager
from .exceptions import ProcessClosedError, MemoryReadError


class MemoryReader:
    """Handles reading values from game process memory.

    Example usage:
        pm = ProcessManager("ImperiumAO.exe")
        pm.attach()

        reader = MemoryReader(pm)
        value = reader.read_int(0x12345678)  # Read 4-byte integer

        pm.detach()
    """

    def __init__(self, process_manager: ProcessManager):
        """Initialize with attached ProcessManager.

        Args:
            process_manager: An attached ProcessManager instance

        Raises:
            ValueError: If process_manager is not attached
        """
        if not process_manager.is_attached:
            raise ValueError("ProcessManager must be attached before creating MemoryReader")

        self.pm = process_manager

    def read_int(self, address: int) -> int:
        """Read 4-byte integer from memory address.

        Args:
            address: Memory address to read from

        Returns:
            Integer value at the specified address

        Raises:
            ProcessClosedError: If game closed during operation
            MemoryReadError: If address is invalid or inaccessible
        """
        # Check process health first
        self._check_process_alive()

        # Validate address is integer
        if not isinstance(address, int):
            raise MemoryReadError(address, "Address must be an integer")

        try:
            # Attempt to read 4-byte integer from memory
            value = self.pm.pm.read_int(address)
            return value

        except TypeError as e:
            # Invalid address format or type issue
            raise MemoryReadError(address, f"Invalid address format: {e}")

        except pymem.exception.WinAPIError as e:
            # Windows API error - typically invalid address or protected memory
            raise MemoryReadError(
                address,
                f"Unable to access memory (address may be invalid or protected)"
            )

        except pymem.exception.MemoryReadError as e:
            # Pymem-specific memory read error
            raise MemoryReadError(address, f"Memory read failed: {e}")

    def read_bytes(self, address: int, size: int) -> bytes:
        """Read raw bytes from memory address.

        Args:
            address: Memory address to read from
            size: Number of bytes to read

        Returns:
            Raw bytes from the specified address

        Raises:
            ProcessClosedError: If game closed during operation
            MemoryReadError: If address is invalid or inaccessible
        """
        # Check process health first
        self._check_process_alive()

        # Validate inputs
        if not isinstance(address, int):
            raise MemoryReadError(address, "Address must be an integer")

        if not isinstance(size, int) or size <= 0:
            raise MemoryReadError(address, "Size must be a positive integer")

        try:
            # Attempt to read raw bytes from memory
            data = self.pm.pm.read_bytes(address, size)
            return data

        except TypeError as e:
            # Invalid address format or type issue
            raise MemoryReadError(address, f"Invalid address format: {e}")

        except pymem.exception.WinAPIError as e:
            # Windows API error - typically invalid address or protected memory
            raise MemoryReadError(
                address,
                f"Unable to access memory (address may be invalid or protected)"
            )

        except pymem.exception.MemoryReadError as e:
            # Pymem-specific memory read error
            raise MemoryReadError(address, f"Memory read failed: {e}")

    def _check_process_alive(self) -> None:
        """Internal: verify process still running, raise if not.

        Raises:
            ProcessClosedError: If the process has closed
        """
        if not self.pm.check_health():
            raise ProcessClosedError(self.pm.process_name)
