"""Coordinate reading functionality for tracking player position in game memory.

This module provides the CoordinateReader class which handles:
- Reading X/Y player coordinates via pointer chains
- Supporting both adjacent and separate coordinate pointer chains
- Proper error handling for memory read failures
"""

from typing import Optional

from src.core import MemoryReader


class CoordinateReader:
    """Reads player X/Y coordinates from game memory via pointer chains.

    Supports two modes:
    1. Adjacent coordinates: Y is at X+4 bytes (common pattern)
    2. Separate pointer chains: X and Y have independent pointer paths

    Example usage:
        pm = ProcessManager("ImperiumClassic.exe")
        pm.attach()
        reader = MemoryReader(pm)

        # Adjacent coordinates (Y = X + 4 bytes)
        coord_reader = CoordinateReader(reader, base_address=0x12345678,
                                         x_offsets=[0x10, 0x20, 0x30])

        # Separate pointer chains
        coord_reader = CoordinateReader(reader, base_address=0x12345678,
                                         x_offsets=[0x10, 0x20, 0x30],
                                         y_offsets=[0x10, 0x20, 0x34])

        x, y = coord_reader.get_position()
        print(f"Player at ({x}, {y})")
    """

    def __init__(
        self,
        memory_reader: MemoryReader,
        base_address: int,
        x_offsets: list[int],
        y_offsets: Optional[list[int]] = None
    ):
        """Initialize coordinate reader with pointer chain configuration.

        Args:
            memory_reader: An attached MemoryReader instance
            base_address: Static base address (e.g., module base + offset)
            x_offsets: Pointer chain offsets for X coordinate
            y_offsets: Pointer chain offsets for Y coordinate.
                       If None, Y is assumed to be at X address + 4 bytes
                       (common pattern for adjacent floats)

        Raises:
            ValueError: If memory_reader is not attached
        """
        if not memory_reader.pm.is_attached:
            raise ValueError("MemoryReader must be attached before creating CoordinateReader")

        self.reader = memory_reader
        self.base_address = base_address
        self.x_offsets = x_offsets
        self.y_offsets = y_offsets

    def get_position(self) -> tuple[float, float]:
        """Read current player X/Y position from game memory.

        Returns:
            Tuple of (x, y) coordinates as floats

        Raises:
            ProcessClosedError: If game closed during operation
            MemoryReadError: If coordinates cannot be read
        """
        # Resolve X pointer chain and read float value
        x_address = self.reader.read_pointer_chain(self.base_address, self.x_offsets)
        x = self.reader.read_float(x_address)

        # Resolve Y pointer chain (or use adjacent offset pattern)
        if self.y_offsets is not None:
            # Separate pointer chain for Y
            y_address = self.reader.read_pointer_chain(self.base_address, self.y_offsets)
        else:
            # Adjacent pattern: Y is X + 4 bytes
            y_address = x_address + 4

        y = self.reader.read_float(y_address)

        return (x, y)
