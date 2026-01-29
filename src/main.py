"""
Imperium Position Tracker - Core Memory Reader

Usage:
    python -m src.main [--process NAME] [--address ADDR]

Options:
    --process NAME    Process name to attach to (default: ImperiumAO.exe)
    --address ADDR    Memory address to read (hex, e.g., 0x12345678)
    --continuous      Continuously read address (Ctrl+C to stop)

If no address provided, just tests process attachment.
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


def main():
    """Main entry point for the Imperium Position Tracker CLI."""
    parser = argparse.ArgumentParser(
        description="Imperium Position Tracker - Core Memory Reader",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--process",
        default="ImperiumAO.exe",
        help="Process name to attach to (default: ImperiumAO.exe)"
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
    args = parser.parse_args()

    print("Imperium Position Tracker v0.1.0")
    print(f"Attempting to attach to: {args.process}")
    print()

    pm = None

    try:
        # Step 1: Attach to process
        pm = ProcessManager(args.process)
        pm.attach()
        print(f"SUCCESS: Attached to {args.process} (PID: {pm.process_id})")
        print()

        # Step 2: If address provided, read it
        if args.address is not None:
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
            print("No address specified. Process attachment successful.")
            print("Use --address 0xADDRESS to read a value.")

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
