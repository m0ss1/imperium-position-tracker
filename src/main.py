"""
Imperium Position Tracker - Core Memory Reader

Usage:
    python -m src.main [--process NAME] [--address ADDR]
    python -m src.main --track --base 0xADDRESS --offsets 0x10,0x20,0x30

Options:
    --process NAME    Process name to attach to (default: ImperiumClassic.exe)
    --address ADDR    Memory address to read (hex, e.g., 0x12345678)
    --continuous      Continuously read address (Ctrl+C to stop)

Position Tracking:
    --track           Enable position tracking mode
    --base ADDR       Base address for pointer chain (hex)
    --offsets LIST    Comma-separated offsets for X pointer chain
    --y-offsets LIST  Optional separate offsets for Y (default: Y is X+4)
    --hz RATE         Refresh rate in Hz (10-30, default 20)
    --int             Read coordinates as integers instead of floats

If no address or --track provided, just tests process attachment.
"""

import argparse
import sys
import time

from src.core import (
    ProcessManager,
    MemoryReader,
    ProcessNotFoundError,
    AccessDeniedError,
    ProcessClosedError,
    MemoryReadError,
)
from src.tracking import CoordinateReader, CoordinateDisplay


def parse_offsets(offset_str: str) -> list[int]:
    """Parse comma-separated hex offsets into list of integers.

    Args:
        offset_str: Comma-separated hex values (e.g., "0x10,0x20,0x30")

    Returns:
        List of integer offsets

    Example:
        >>> parse_offsets("0x10,0x20,0x30")
        [16, 32, 48]
    """
    if not offset_str:
        return []
    parts = [p.strip() for p in offset_str.split(',')]
    return [int(p, 0) for p in parts if p]


def main():
    """Main entry point for the Imperium Position Tracker CLI."""
    parser = argparse.ArgumentParser(
        description="Imperium Position Tracker - Core Memory Reader",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--process",
        default="ImperiumClassic.exe",
        help="Process name to attach to (default: ImperiumClassic.exe)"
    )
    parser.add_argument(
        "--address",
        type=lambda x: int(x, 0),
        help="Memory address to read (hex supported, e.g., 0x12345678)"
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Continuously read address (Ctrl+C to stop)"
    )

    # Position tracking arguments
    parser.add_argument(
        "--track",
        action="store_true",
        help="Enable position tracking mode (requires --base and --offsets)"
    )
    parser.add_argument(
        "--base",
        type=lambda x: int(x, 0),
        help="Base address for pointer chain (hex, e.g., 0x12345678)"
    )
    parser.add_argument(
        "--offsets",
        type=str,
        help="Comma-separated offsets for X pointer chain (e.g., 0x10,0x20,0x30)"
    )
    parser.add_argument(
        "--y-offsets",
        type=str,
        dest="y_offsets",
        help="Optional separate offsets for Y (default: Y is X+4 bytes)"
    )
    parser.add_argument(
        "--hz",
        type=int,
        default=20,
        help="Refresh rate in Hz (10-30, default 20)"
    )
    parser.add_argument(
        "--int",
        action="store_true",
        dest="use_int",
        help="Read coordinates as integers instead of floats"
    )

    args = parser.parse_args()

    # Validate tracking mode arguments
    if args.track:
        if args.base is None:
            print("ERROR: --track requires --base argument")
            print("Example: --track --base 0x12345678 --offsets 0x10,0x20")
            sys.exit(1)
        if args.offsets is None:
            print("ERROR: --track requires --offsets argument")
            print("Example: --track --base 0x12345678 --offsets 0x10,0x20")
            sys.exit(1)

    print("Imperium Position Tracker v0.2.0")
    print(f"Attempting to attach to: {args.process}")
    print()

    pm = None

    try:
        # Step 1: Attach to process
        pm = ProcessManager(args.process)
        pm.attach()
        print(f"SUCCESS: Attached to {args.process} (PID: {pm.process_id})")
        print()

        # Step 2: Handle tracking mode or address reading
        if args.track:
            # Position tracking mode
            reader = MemoryReader(pm)

            # Parse offsets
            x_offsets = parse_offsets(args.offsets)
            y_offsets = parse_offsets(args.y_offsets) if args.y_offsets else None

            print(f"Base address: {hex(args.base)}")
            print(f"X offsets: {[hex(o) for o in x_offsets]}")
            if y_offsets:
                print(f"Y offsets: {[hex(o) for o in y_offsets]}")
            else:
                print("Y offsets: [adjacent mode - X+4 bytes]")
            print(f"Value type: {'integer' if args.use_int else 'float'}")
            print()

            # Create coordinate reader and display
            value_type = 'int' if args.use_int else 'float'
            coord_reader = CoordinateReader(
                reader,
                base_address=args.base,
                x_offsets=x_offsets,
                y_offsets=y_offsets,
                value_type=value_type
            )

            display = CoordinateDisplay(coord_reader, refresh_hz=args.hz)
            display.run()

        elif args.address is not None:
            # Direct address reading mode
            reader = MemoryReader(pm)

            if args.continuous:
                print(f"Reading {hex(args.address)} continuously (Ctrl+C to stop)...")
                print()
                try:
                    while True:
                        value = reader.read_int(args.address)
                        print(f"  {hex(args.address)} = {value}")
                        time.sleep(0.5)
                except KeyboardInterrupt:
                    print()
                    print("Stopped by user.")
            else:
                value = reader.read_int(args.address)
                print(f"Value at {hex(args.address)}: {value}")
        else:
            print("No address or --track specified. Process attachment successful.")
            print()
            print("Usage examples:")
            print("  Read address:      python -m src.main --address 0x12345678")
            print("  Track position:    python -m src.main --track --base 0x12345678 --offsets 0x10,0x20")

    except ProcessNotFoundError as e:
        print(f"ERROR: {e}")
        print()
        print("Make sure the game is running.")
        sys.exit(1)

    except AccessDeniedError as e:
        print(f"ERROR: {e}")
        print()
        print("Try running this tool as Administrator.")
        sys.exit(2)

    except ProcessClosedError as e:
        print(f"ERROR: {e}")
        print()
        print("The game closed during operation.")
        sys.exit(3)

    except MemoryReadError as e:
        print(f"ERROR: {e}")
        print()
        print("Check if the address is valid.")
        sys.exit(4)

    finally:
        if pm is not None:
            pm.detach()


if __name__ == "__main__":
    main()
