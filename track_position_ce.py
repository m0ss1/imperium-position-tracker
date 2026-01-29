#!/usr/bin/env python
"""Position tracker using Cheat Engine bridge (no admin required).

Run this while CE is attached to ImperiumClassic.exe with the Lua script loaded.
Press Ctrl+C to stop.
"""
import json
import struct
import time
import sys
import win32file
import pywintypes

PIPE_NAME = r"\\.\pipe\CE_MCP_Bridge_v99"

# Discovered addresses for ImperiumClassic.exe
X_ADDRESS = "ImperiumClassic.exe+653386"
Y_ADDRESS = "ImperiumClassic.exe+653524"

def send_command(handle, method, params=None):
    """Send command to CE Bridge."""
    request = {"jsonrpc": "2.0", "method": method, "params": params or {}, "id": 1}
    req_json = json.dumps(request).encode('utf-8')
    header = struct.pack('<I', len(req_json))
    win32file.WriteFile(handle, header + req_json)

    resp_header = win32file.ReadFile(handle, 4)[1]
    resp_len = struct.unpack('<I', resp_header)[0]
    resp_body = win32file.ReadFile(handle, resp_len)[1]
    response = json.loads(resp_body.decode('utf-8', errors='replace'))
    return response.get('result', response)

def main():
    print("ImperiumClassic Position Tracker (via CE Bridge)")
    print("=" * 50)
    print(f"X Address: {X_ADDRESS}")
    print(f"Y Address: {Y_ADDRESS}")
    print()
    print("Press Ctrl+C to stop")
    print("-" * 50)
    print()

    try:
        handle = win32file.CreateFile(
            PIPE_NAME,
            win32file.GENERIC_READ | win32file.GENERIC_WRITE,
            0, None, win32file.OPEN_EXISTING, 0, None
        )
    except pywintypes.error as e:
        print(f"ERROR: Cannot connect to CE Bridge: {e}")
        print("\nMake sure:")
        print("  1. Cheat Engine is running")
        print("  2. The Lua script is loaded (ce_mcp_bridge.lua)")
        print("  3. CE is attached to ImperiumClassic.exe")
        sys.exit(1)

    try:
        while True:
            # Read X
            result_x = send_command(handle, "read_integer", {"address": X_ADDRESS, "type": "dword"})
            x = result_x.get('value', '???') if result_x.get('success') else '???'

            # Read Y
            result_y = send_command(handle, "read_integer", {"address": Y_ADDRESS, "type": "dword"})
            y = result_y.get('value', '???') if result_y.get('success') else '???'

            # Display
            print(f"Position: X: {x:6}  Y: {y:6}    ", end='\r')
            sys.stdout.flush()

            time.sleep(0.1)  # 10 Hz

    except KeyboardInterrupt:
        print()
        print()
        print("Stopped by user.")
    finally:
        win32file.CloseHandle(handle)

if __name__ == "__main__":
    main()
