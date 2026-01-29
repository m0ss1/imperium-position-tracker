"""Coordinate reading functionality for tracking player position in game memory.

This module provides the CoordinateReader class which handles:
- Reading X/Y player coordinates via pointer chains or static offsets
- Supporting both adjacent and separate coordinate paths
- Supporting both float and integer coordinate values
- Proper error handling for memory read failures
"""

from typing import Optional, Literal, Union

from src.core import MemoryReader


class CoordinateReader:
    """Reads player X/Y coordinates from game memory.

    Supports multiple modes:
    1. Pointer chains: Multi-level pointer dereferencing
    2. Static offsets: Direct module base + offset addressing
    3. Float or Integer values: Configurable value type

    Example usage:
        pm = ProcessManager("ImperiumClassic.exe")
        pm.attach()
        reader = MemoryReader(pm)

        # Pointer chains with float values (default)
        coord_reader = CoordinateReader(reader, base_address=0x12345678,
                                         x_offsets=[0x10, 0x20, 0x30])

        # Static offsets with integer values (ImperiumClassic style)
        coord_reader = CoordinateReader(reader, base_address=0x00400000,
                                         x_offsets=[0x653386],
                                         y_offsets=[0x653524],
                                         value_type='int')

        x, y = coord_reader.get_position()
        print(f"Player at ({x}, {y})")
    """

    def __init__(
        self,
        memory_reader: MemoryReader,
        base_address: int,
        x_offsets: list[int],
        y_offsets: Optional[list[int]] = None,
        value_type: Literal['float', 'int'] = 'float'
    ):
        """Initialize coordinate reader with pointer chain configuration.

        Args:
            memory_reader: An attached MemoryReader instance
            base_address: Static base address (e.g., module base + offset)
            x_offsets: Pointer chain offsets for X coordinate
            y_offsets: Pointer chain offsets for Y coordinate.
                       If None, Y is assumed to be at X address + 4 bytes
            value_type: 'float' for 4-byte floats, 'int' for 4-byte integers

        Raises:
            ValueError: If memory_reader is not attached
        """
        if not memory_reader.pm.is_attached:
            raise ValueError("MemoryReader must be attached before creating CoordinateReader")

        self.reader = memory_reader
        self.base_address = base_address
        self.x_offsets = x_offsets
        self.y_offsets = y_offsets
        self.value_type = value_type

    def get_position(self) -> tuple[Union[float, int], Union[float, int]]:
        """Read current player X/Y position from game memory.

        Returns:
            Tuple of (x, y) coordinates (float or int based on value_type)

        Raises:
            ProcessClosedError: If game closed during operation
            MemoryReadError: If coordinates cannot be read
        """
        # Select read function based on value type
        read_value = self.reader.read_float if self.value_type == 'float' else self.reader.read_int

        # Resolve X pointer chain and read value
        x_address = self.reader.read_pointer_chain(self.base_address, self.x_offsets)
        x = read_value(x_address)

        # Resolve Y pointer chain (or use adjacent offset pattern)
        if self.y_offsets is not None:
            # Separate pointer chain for Y
            y_address = self.reader.read_pointer_chain(self.base_address, self.y_offsets)
        else:
            # Adjacent pattern: Y is X + 4 bytes
            y_address = x_address + 4

        y = read_value(y_address)

        return (x, y)
