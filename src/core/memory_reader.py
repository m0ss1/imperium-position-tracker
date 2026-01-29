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
        # Check process health first
        self._check_process_alive()

        # Validate address is integer
        if not isinstance(address, int):
            raise MemoryReadError(address, "Address must be an integer")

        try:
            # Attempt to read 4-byte float from memory
            value = self.pm.pm.read_float(address)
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
        # Check process health first
        self._check_process_alive()

        # Handle empty offsets - just return base address
        if not offsets:
            return base_address

        # Single offset - no dereferencing needed, just add offset
        if len(offsets) == 1:
            return base_address + offsets[0]

        # Walk chain: dereference all except last offset
        address = base_address
        for offset in offsets[:-1]:
            address = self.read_int(address + offset)

        # Add final offset without dereferencing
        return address + offsets[-1]

    def _check_process_alive(self) -> None:
        """Internal: verify process still running, raise if not.

        Raises:
            ProcessClosedError: If the process has closed
        """
        if not self.pm.check_health():
            raise ProcessClosedError(self.pm.process_name)
