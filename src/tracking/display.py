"""Real-time console display for player coordinates.

This module provides the CoordinateDisplay class which handles:
- Smooth real-time console output using carriage return
- Configurable refresh rate (10-30 Hz)
- Graceful error handling for process closure
"""

import sys
import time

from src.core import ProcessClosedError, MemoryReadError


class CoordinateDisplay:
    """Handles real-time console display of player coordinates.

    Uses carriage return (\r) for smooth in-place updates without flicker.
    Designed for continuous position monitoring with graceful error handling.

    Example usage:
        from src.tracking import CoordinateReader, CoordinateDisplay

        # Setup reader (assumes ProcessManager and MemoryReader configured)
        coord_reader = CoordinateReader(memory_reader, base_address, offsets)

        # Create display with default 20 Hz refresh
        display = CoordinateDisplay(coord_reader)

        # Run until Ctrl+C
        display.run()
    """

    def __init__(self, coordinate_reader, refresh_hz: int = 20):
        """Initialize display.

        Args:
            coordinate_reader: Object with get_position() returning (x, y) tuple
            refresh_hz: Update frequency in Hz (10-30, default 20)

        Raises:
            ValueError: If refresh_hz outside 10-30 range
        """
        if refresh_hz < 10 or refresh_hz > 30:
            raise ValueError("Refresh rate must be 10-30 Hz")

        self.reader = coordinate_reader
        self.interval = 1.0 / refresh_hz
        self.hz = refresh_hz

    def run(self):
        """Run continuous display loop until Ctrl+C.

        Uses carriage return (\r) for smooth in-place updates.
        Catches KeyboardInterrupt for graceful exit.

        Output format:
            Position: X: {x:10.2f}  Y: {y:10.2f}  [{hz} Hz]

        The padding ensures previous output is fully overwritten.
        """
        print(f"Position Tracking Mode ({self.hz} Hz) - Press Ctrl+C to stop")
        print("-" * 50)
        print()

        try:
            while True:
                x, y = self.reader.get_position()

                # Format based on value type (integers vs floats)
                if isinstance(x, int) and isinstance(y, int):
                    output = f"Position: X: {x:6d}  Y: {y:6d}  [{self.hz} Hz]    "
                else:
                    output = f"Position: X: {x:10.2f}  Y: {y:10.2f}  [{self.hz} Hz]    "

                # Print with carriage return (no newline) for in-place update
                print(output, end='\r')
                sys.stdout.flush()

                time.sleep(self.interval)

        except KeyboardInterrupt:
            # Graceful exit on Ctrl+C
            print()  # Move to new line
            print()
            print("Position tracking stopped by user.")

        except ProcessClosedError as e:
            print()  # Move to new line
            print()
            print(f"ERROR: {e}")
            print("The game closed during position tracking.")

        except MemoryReadError as e:
            print()  # Move to new line
            print()
            print(f"ERROR: {e}")
            print("Failed to read coordinates from memory.")
