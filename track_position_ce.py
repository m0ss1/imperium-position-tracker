#!/usr/bin/env python
"""Position tracker using Cheat Engine bridge (no admin required).

Run this while Cheat Engine is open with the MCP Lua bridge loaded.
Press Ctrl+C to stop.
"""
import argparse
from dataclasses import dataclass, replace
import json
import struct
import time
import sys

from csv_logger import PositionCsvLogger

PIPE_NAME = r"\\.\pipe\CE_MCP_Bridge_v99"


@dataclass(frozen=True)
class PositionPreset:
    """Known coordinate addresses for a supported game client."""

    process_name: str
    x_address: str
    y_address: str


@dataclass(frozen=True)
class TrackerConfig:
    """Runtime configuration for CE bridge position tracking."""

    process_name: str
    x_address: str
    y_address: str
    interval_seconds: float


@dataclass(frozen=True)
class EntitySlot:
    """One active entity-like coordinate slot discovered in memory."""

    index: int
    address: str
    x: int
    y: int
    kind: int
    detail: int
    confidence: int
    distance: int | None = None

    @property
    def position(self) -> tuple[int, int]:
        return (self.x, self.y)


@dataclass(frozen=True)
class EntityScanResult:
    """Parsed result from the CoverAO entity discovery scan."""

    local_x: int | None
    local_y: int | None
    local_x_address: str
    local_y_address: str
    table_anchor: str | None
    stride: str | None
    neighbor_count: int
    slots: list[EntitySlot]


PRESETS = {
    "coverao": PositionPreset(
        process_name="CoverAO.exe",
        x_address="CoverAO.exe+54FC68",
        y_address="CoverAO.exe+54FC6C",
    ),
    "imperiumclassic": PositionPreset(
        process_name="ImperiumClassic.exe",
        x_address="ImperiumClassic.exe+653386",
        y_address="ImperiumClassic.exe+653524",
    ),
}


KNOWN_ENTITY_NAMES_BY_DETAIL = {
    14: "Lobo",
}


def parse_args(argv=None):
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Track AO client position through the Cheat Engine MCP bridge."
    )
    parser.add_argument(
        "--preset",
        choices=sorted(PRESETS),
        default="coverao",
        help="Known client preset to use (default: coverao)",
    )
    parser.add_argument(
        "--process",
        help="Override process name to attach CE to",
    )
    parser.add_argument(
        "--x-address",
        help="Override X coordinate address expression",
    )
    parser.add_argument(
        "--y-address",
        help="Override Y coordinate address expression",
    )
    parser.add_argument(
        "--hz",
        type=int,
        default=10,
        help="Refresh rate in Hz, from 1 to 30 (default: 10)",
    )
    parser.add_argument(
        "--discover-entities",
        action="store_true",
        help="Run a one-shot read-only CoverAO entity/NPC coordinate discovery scan",
    )
    parser.add_argument(
        "--track-entities",
        action="store_true",
        help="Track nearby CoverAO entity/NPC coordinate slots in real time",
    )
    parser.add_argument(
        "--entity-radius",
        "--radius",
        type=int,
        dest="entity_radius",
        default=30,
        help="Coordinate radius around the local player for entity discovery (default: 30)",
    )
    parser.add_argument(
        "--entity-limit",
        type=int,
        default=80,
        help="Maximum discovered entity slots to print (default: 80)",
    )
    parser.add_argument(
        "--slot-window",
        type=int,
        default=32,
        help="Entity slots to read before/after the discovered anchor (default: 32)",
    )
    parser.add_argument(
        "--csv",
        metavar="PATH",
        help="Append timestamped position records to this CSV file",
    )
    return parser.parse_args(argv)


def build_config(args) -> TrackerConfig:
    """Build runtime config from parsed args and selected preset."""
    if args.hz < 1 or args.hz > 30:
        raise ValueError("--hz must be between 1 and 30")

    preset = PRESETS[args.preset]
    return TrackerConfig(
        process_name=args.process or preset.process_name,
        x_address=args.x_address or preset.x_address,
        y_address=args.y_address or preset.y_address,
        interval_seconds=1.0 / args.hz,
    )


def _load_win32_modules():
    try:
        import win32file
        import pywintypes
    except ImportError as e:
        print(f"ERROR: Missing dependency: {e}")
        print("Install dependencies with: pip install -r requirements.txt")
        sys.exit(1)
    return win32file, pywintypes



def send_command(handle, method, params=None, win32file_module=None):
    """Send command to CE Bridge."""
    if win32file_module is None:
        win32file_module, _ = _load_win32_modules()

    request = {"jsonrpc": "2.0", "method": method, "params": params or {}, "id": 1}
    req_json = json.dumps(request).encode('utf-8')
    header = struct.pack('<I', len(req_json))
    win32file_module.WriteFile(handle, header + req_json)

    resp_header = win32file_module.ReadFile(handle, 4)[1]
    resp_len = struct.unpack('<I', resp_header)[0]
    resp_body = win32file_module.ReadFile(handle, resp_len)[1]
    response = json.loads(resp_body.decode('utf-8', errors='replace'))
    return response.get('result', response)


def connect_bridge(win32file, pywintypes):
    """Open the CE MCP named pipe."""
    try:
        return win32file.CreateFile(
            PIPE_NAME,
            win32file.GENERIC_READ | win32file.GENERIC_WRITE,
            0, None, win32file.OPEN_EXISTING, 0, None
        )
    except pywintypes.error as e:
        print(f"ERROR: Cannot connect to CE Bridge: {e}")
        print("\nMake sure:")
        print("  1. Cheat Engine is running")
        print("  2. The Lua script is loaded (ce_mcp_bridge.lua)")
        print("  3. The bridge log says it is listening on CE_MCP_Bridge_v99")
        sys.exit(1)


def read_position(handle, config: TrackerConfig, win32file):
    """Read current X/Y coordinates through CE bridge."""
    result_x = send_command(
        handle,
        "read_integer",
        {"address": config.x_address, "type": "dword"},
        win32file_module=win32file,
    )
    result_y = send_command(
        handle,
        "read_integer",
        {"address": config.y_address, "type": "dword"},
        win32file_module=win32file,
    )

    x = result_x.get('value', '???') if result_x.get('success') else '???'
    y = result_y.get('value', '???') if result_y.get('success') else '???'
    return x, y


def parse_entity_scan_output(output: str) -> EntityScanResult:
    """Parse tab-separated output returned by the CE Lua discovery scan."""
    local_x = None
    local_y = None
    local_x_address = "?"
    local_y_address = "?"
    table_anchor = None
    stride = None
    neighbor_count = 0
    slots = []

    for raw_line in output.splitlines():
        parts = raw_line.strip().split("\t")
        if not parts:
            continue

        try:
            if parts[0] == "local" and len(parts) >= 5:
                local_x = int(parts[1])
                local_y = int(parts[2])
                local_x_address = parts[3]
                local_y_address = parts[4]
            elif parts[0] == "table" and len(parts) >= 4:
                table_anchor = parts[1]
                stride = parts[2]
                neighbor_count = int(parts[3])
            elif parts[0] == "slot" and len(parts) >= 8:
                slots.append(
                    EntitySlot(
                        index=int(parts[1]),
                        address=parts[2],
                        x=int(parts[3]),
                        y=int(parts[4]),
                        kind=int(parts[5]),
                        detail=int(parts[6]),
                        confidence=int(parts[7]),
                        distance=int(parts[8]) if len(parts) >= 9 else None,
                    )
                )
        except ValueError:
            continue

    return EntityScanResult(
        local_x=local_x,
        local_y=local_y,
        local_x_address=local_x_address,
        local_y_address=local_y_address,
        table_anchor=table_anchor,
        stride=stride,
        neighbor_count=neighbor_count,
        slots=slots,
    )


def format_entity_scan_result(result: EntityScanResult) -> str:
    """Format discovered entity-like slots for console output."""
    lines = [
        f"Local player: ({result.local_x}, {result.local_y}) "
        f"[{result.local_x_address}, {result.local_y_address}]"
    ]

    if result.table_anchor and result.stride:
        lines.append(
            f"Candidate table: {result.table_anchor} stride {result.stride} "
            f"({result.neighbor_count} neighboring active slots)"
        )
    else:
        lines.append("Candidate table: none found")

    if not result.slots:
        lines.append("No entity-like coordinate slots found near the local player.")
        return "\n".join(lines)

    lines.append("")
    lines.append("Discovered slots:")
    for slot in result.slots:
        name = resolve_entity_name(slot)
        name_part = f" name={name}" if name else ""
        lines.append(
            f"  slot {slot.index:02d}  {slot.address}  "
            f"({slot.x}, {slot.y})  kind={slot.kind} detail={slot.detail} "
            f"confidence={slot.confidence}{name_part}"
        )

    return "\n".join(lines)


def resolve_entity_name(slot: EntitySlot) -> str | None:
    """Resolve known entity display names from observed slot fields."""
    return KNOWN_ENTITY_NAMES_BY_DETAIL.get(slot.detail)


def tile_distance(player_x: int, player_y: int, slot: EntitySlot) -> int:
    """Return tile radius distance using Chebyshev distance."""
    return max(abs(slot.x - player_x), abs(slot.y - player_y))


def filter_nearby_slots(
    slots: list[EntitySlot],
    player_x: int | None,
    player_y: int | None,
    radius: int,
) -> list[EntitySlot]:
    """Return active slots within radius, sorted by distance then slot index."""
    if player_x is None or player_y is None:
        return []

    nearby = []
    for slot in slots:
        distance = tile_distance(player_x, player_y, slot)
        if distance <= radius:
            nearby.append(replace(slot, distance=distance))

    return sorted(nearby, key=lambda slot: (slot.distance or 0, slot.index, slot.address))


def format_entity_tracking_frame(frame: EntityScanResult, radius: int) -> str:
    """Format a continuous entity tracking frame."""
    lines = [
        f"Player: ({frame.local_x}, {frame.local_y})",
        f"Table: {frame.table_anchor or '?'} stride {frame.stride or '?'}",
        "",
        f"Nearby entities within {radius} tiles:",
    ]

    if not frame.slots:
        lines.append("  none")
        return "\n".join(lines)

    for slot in frame.slots:
        distance = slot.distance
        if distance is None and frame.local_x is not None and frame.local_y is not None:
            distance = tile_distance(frame.local_x, frame.local_y, slot)
        name = resolve_entity_name(slot) or "?"
        lines.append(
            f"  slot {slot.index:02d}  {name:<12} ({slot.x}, {slot.y})  "
            f"dist={distance}  kind={slot.kind} detail={slot.detail}  {slot.address}"
        )

    return "\n".join(lines)


def build_entity_discovery_lua(config: TrackerConfig, radius: int, limit: int) -> str:
    """Build CE Lua code for a one-shot CoverAO entity coordinate scan."""
    x_expr = json.dumps(config.x_address)
    y_expr = json.dumps(config.y_address)
    radius = max(1, min(radius, 200))
    limit = max(1, min(limit, 500))

    return f"""
local function hx(n) return string.format('0x%08X', tonumber(n) or 0) end
local function safeInt(a)
  local ok, v = pcall(readInteger, a)
  if ok and v ~= nil then return v end
  return nil
end
local function u32(bytes, i)
  local b1 = bytes[i] or 0
  local b2 = bytes[i + 1] or 0
  local b3 = bytes[i + 2] or 0
  local b4 = bytes[i + 3] or 0
  return b1 + b2 * 256 + b3 * 65536 + b4 * 16777216
end

local out = {{}}
local xAddr = getAddressSafe({x_expr})
local yAddr = getAddressSafe({y_expr})
local lx = xAddr and readInteger(xAddr) or -1
local ly = yAddr and readInteger(yAddr) or -1
out[#out + 1] = table.concat({{'local', tostring(lx), tostring(ly), hx(xAddr or 0), hx(yAddr or 0)}}, '\\t')

local ok, regions = pcall(enumMemoryRegions)
if not ok or not regions or lx < 0 or ly < 0 then
  return table.concat(out, '\\n')
end

local radius = {radius}
local limit = {limit}
local stride = 0x5B0
local candidates = {{}}
local byAddr = {{}}
local chunkSize = 262144

for _, r in ipairs(regions) do
  local base = tonumber(r.BaseAddress or 0) or 0
  local size = tonumber(r.RegionSize or 0) or 0
  local state = tonumber(r.State or 0) or 0
  local prot = tonumber(r.Protect or 0) or 0
  local p = prot % 256
  local readableWritable = state == 0x1000 and prot < 0x100 and
    (p == 0x04 or p == 0x08 or p == 0x40 or p == 0x80)

  if readableWritable and size > 0 and base < 0x80000000 then
    local offset = 0
    while offset < size do
      local n = math.min(chunkSize, size - offset)
      local addr = base + offset
      local bytes = readBytes(addr, n, true)
      if bytes and #bytes >= 24 then
        local startShift = addr % 4
        local i = startShift == 0 and 1 or (5 - startShift)
        local limitIndex = #bytes - 23
        while i <= limitIndex do
          local x = u32(bytes, i)
          if x >= lx - radius and x <= lx + radius then
            local y = u32(bytes, i + 4)
            if y >= ly - radius and y <= ly + radius then
              local marker = u32(bytes, i - 8)
              local kind = u32(bytes, i - 4)
              if marker == 0x01000000 and (kind == 3 or kind == 4) then
                local slotAddr = addr + i - 1
                local detail = u32(bytes, i + 20)
                local candidate = {{
                  addr = slotAddr,
                  x = x,
                  y = y,
                  kind = kind,
                  detail = detail,
                  confidence = 0,
                }}
                candidates[#candidates + 1] = candidate
                byAddr[string.format('%X', slotAddr)] = candidate
              end
            end
          end
          i = i + 4
        end
      end
      offset = offset + n
    end
  end
end

for _, c in ipairs(candidates) do
  local count = 0
  for n = -12, 12 do
    if n ~= 0 and byAddr[string.format('%X', c.addr + n * stride)] then
      count = count + 1
    end
  end
  c.confidence = count
end

table.sort(candidates, function(a, b)
  if a.confidence ~= b.confidence then return a.confidence > b.confidence end
  return a.addr < b.addr
end)

local best = candidates[1]
if not best then
  return table.concat(out, '\\n')
end

out[#out + 1] = table.concat({{'table', hx(best.addr), '0x5B0', tostring(best.confidence)}}, '\\t')

local slots = {{}}
for _, c in ipairs(candidates) do
  local diff = c.addr - best.addr
  local idx = diff >= 0 and math.floor(diff / stride + 0.5) or math.ceil(diff / stride - 0.5)
  if best.addr + idx * stride == c.addr and math.abs(idx) <= 32 then
    c.index = idx
    slots[#slots + 1] = c
  end
end

table.sort(slots, function(a, b) return a.index < b.index end)
for i = 1, math.min(#slots, limit) do
  local c = slots[i]
  out[#out + 1] = table.concat({{
    'slot',
    tostring(c.index),
    hx(c.addr),
    tostring(c.x),
    tostring(c.y),
    tostring(c.kind),
    tostring(c.detail),
    tostring(c.confidence),
  }}, '\\t')
end

return table.concat(out, '\\n')
"""


def discover_entities(handle, config: TrackerConfig, win32file, radius: int, limit: int) -> EntityScanResult:
    """Run a one-shot read-only entity discovery scan through CE Lua."""
    lua = build_entity_discovery_lua(config, radius=radius, limit=limit)
    result = send_command(
        handle,
        "evaluate_lua",
        {"code": lua},
        win32file_module=win32file,
    )
    return parse_entity_scan_output(result.get("result", ""))


def build_entity_tracking_lua(
    config: TrackerConfig,
    table_anchor: str,
    stride: str,
    radius: int,
    limit: int,
    slot_window: int,
) -> str:
    """Build CE Lua code for fast repeated reads from a discovered entity table."""
    x_expr = json.dumps(config.x_address)
    y_expr = json.dumps(config.y_address)
    anchor_expr = json.dumps(table_anchor)
    radius = max(1, min(radius, 200))
    limit = max(1, min(limit, 500))
    slot_window = max(1, min(slot_window, 256))

    try:
        stride_value = int(stride, 0)
    except (TypeError, ValueError):
        stride_value = 0x5B0

    return f"""
local function hx(n) return string.format('0x%08X', tonumber(n) or 0) end
local function safeInt(a)
  local ok, v = pcall(readInteger, a)
  if ok and v ~= nil then return v end
  return nil
end
local function tileDistance(px, py, x, y)
  local dx = math.abs(x - px)
  local dy = math.abs(y - py)
  if dx > dy then return dx end
  return dy
end

local out = {{}}
local xAddr = getAddressSafe({x_expr})
local yAddr = getAddressSafe({y_expr})
local anchor = getAddressSafe({anchor_expr})
local lx = xAddr and readInteger(xAddr) or -1
local ly = yAddr and readInteger(yAddr) or -1
out[#out + 1] = table.concat({{'local', tostring(lx), tostring(ly), hx(xAddr or 0), hx(yAddr or 0)}}, '\\t')

local stride = {stride_value}
local radius = {radius}
local limit = {limit}
local slotWindow = {slot_window}
out[#out + 1] = table.concat({{'table', hx(anchor or 0), string.format('0x%X', stride), '0'}}, '\\t')

if not anchor or lx < 0 or ly < 0 then
  return table.concat(out, '\\n')
end

local slots = {{}}
for idx = -slotWindow, slotWindow do
  local addr = anchor + idx * stride
  local marker = safeInt(addr - 8)
  local kind = safeInt(addr - 4)
  local x = safeInt(addr)
  local y = safeInt(addr + 4)
  local detail = safeInt(addr + 20)
  if marker == 0x01000000 and (kind == 3 or kind == 4) and x and y and detail then
    if x >= 0 and x <= 10000 and y >= 0 and y <= 10000 then
      local dist = tileDistance(lx, ly, x, y)
      if dist <= radius then
        slots[#slots + 1] = {{
          index = idx,
          address = addr,
          x = x,
          y = y,
          kind = kind,
          detail = detail,
          distance = dist,
        }}
      end
    end
  end
end

table.sort(slots, function(a, b)
  if a.distance ~= b.distance then return a.distance < b.distance end
  return a.index < b.index
end)

for i = 1, math.min(#slots, limit) do
  local c = slots[i]
  out[#out + 1] = table.concat({{
    'slot',
    tostring(c.index),
    hx(c.address),
    tostring(c.x),
    tostring(c.y),
    tostring(c.kind),
    tostring(c.detail),
    '0',
    tostring(c.distance),
  }}, '\\t')
end

return table.concat(out, '\\n')
"""


def read_entity_tracking_frame(
    handle,
    config: TrackerConfig,
    win32file,
    table_anchor: str,
    stride: str,
    radius: int,
    limit: int,
    slot_window: int,
) -> EntityScanResult:
    """Read one live entity tracking frame from a discovered table."""
    lua = build_entity_tracking_lua(
        config,
        table_anchor=table_anchor,
        stride=stride,
        radius=radius,
        limit=limit,
        slot_window=slot_window,
    )
    result = send_command(
        handle,
        "evaluate_lua",
        {"code": lua},
        win32file_module=win32file,
    )
    return parse_entity_scan_output(result.get("result", ""))


def log_player_sample(logger: PositionCsvLogger, x, y) -> bool:
    """Log a player position row, skipping failed ('???') bridge reads."""
    if not isinstance(x, int) or not isinstance(y, int):
        return False
    logger.log_player(x, y)
    return True


def log_tracking_frame(logger: PositionCsvLogger, frame: EntityScanResult) -> None:
    """Log one entity tracking frame: player row plus one row per slot."""
    # Without a local position the distance column cannot be computed, so
    # the whole frame is skipped intentionally.
    if frame.local_x is None or frame.local_y is None:
        return

    logger.log_player(frame.local_x, frame.local_y)
    for slot in frame.slots:
        distance = slot.distance
        if distance is None:
            distance = tile_distance(frame.local_x, frame.local_y, slot)
        logger.log_entity(
            slot=slot.index,
            name=resolve_entity_name(slot) or "",
            x=slot.x,
            y=slot.y,
            distance=distance,
            kind=slot.kind,
            detail=slot.detail,
        )


def main(argv=None):
    args = parse_args(argv)
    try:
        config = build_config(args)
    except ValueError as e:
        print(f"ERROR: {e}")
        sys.exit(2)

    win32file, pywintypes = _load_win32_modules()

    print("AO Position Tracker (via CE Bridge)")
    print("=" * 50)
    print(f"Process: {config.process_name}")
    print(f"X Address: {config.x_address}")
    print(f"Y Address: {config.y_address}")
    print()
    print("Press Ctrl+C to stop")
    print("-" * 50)
    print()

    handle = connect_bridge(win32file, pywintypes)
    attach_result = send_command(
        handle,
        "open_process",
        {"process_id_or_name": config.process_name},
        win32file_module=win32file,
    )
    if not attach_result.get("success"):
        print(f"ERROR: CE could not attach to {config.process_name}")
        print(attach_result.get("error", attach_result))
        win32file.CloseHandle(handle)
        sys.exit(3)

    print(f"Attached to {attach_result.get('process_name')} (PID: {attach_result.get('process_id')})")
    print()

    if args.discover_entities:
        print("Running read-only entity discovery scan...")
        print()
        scan_result = discover_entities(
            handle,
            config,
            win32file,
            radius=args.entity_radius,
            limit=args.entity_limit,
        )
        print(format_entity_scan_result(scan_result))
        win32file.CloseHandle(handle)
        return

    position_log = None
    if args.csv:
        try:
            position_log = PositionCsvLogger(args.csv)
        except OSError as e:
            print(f"ERROR: Cannot open CSV file {args.csv}: {e}", file=sys.stderr)
            win32file.CloseHandle(handle)
            sys.exit(2)
        print(f"Logging positions to {args.csv}")
        print()

    if args.track_entities:
        print("Running initial entity table discovery...")
        discovery = discover_entities(
            handle,
            config,
            win32file,
            radius=max(args.entity_radius, 30),
            limit=args.entity_limit,
        )
        if not discovery.table_anchor or not discovery.stride:
            print(format_entity_scan_result(discovery))
            print()
            print("ERROR: Could not find a candidate entity table.")
            win32file.CloseHandle(handle)
            sys.exit(4)

        print(
            f"Tracking from {discovery.table_anchor} "
            f"stride {discovery.stride} radius {args.entity_radius}"
        )
        print()

        empty_frames = 0
        try:
            while True:
                frame = read_entity_tracking_frame(
                    handle,
                    config,
                    win32file,
                    table_anchor=discovery.table_anchor,
                    stride=discovery.stride,
                    radius=args.entity_radius,
                    limit=args.entity_limit,
                    slot_window=args.slot_window,
                )
                print("\033[2J\033[H" + format_entity_tracking_frame(frame, args.entity_radius), end="")
                sys.stdout.flush()

                if position_log:
                    log_tracking_frame(position_log, frame)

                if frame.slots:
                    empty_frames = 0
                else:
                    empty_frames += 1

                if empty_frames >= max(3, args.hz * 2):
                    refreshed = discover_entities(
                        handle,
                        config,
                        win32file,
                        radius=max(args.entity_radius, 30),
                        limit=args.entity_limit,
                    )
                    if refreshed.table_anchor and refreshed.stride:
                        discovery = refreshed
                    empty_frames = 0

                time.sleep(config.interval_seconds)
        except KeyboardInterrupt:
            print()
            print()
            print("Stopped by user.")
        finally:
            if position_log:
                position_log.close()
            win32file.CloseHandle(handle)
        return

    try:
        while True:
            x, y = read_position(handle, config, win32file)
            print(f"Position: X: {x:6}  Y: {y:6}    ", end='\r')
            sys.stdout.flush()

            if position_log:
                log_player_sample(position_log, x, y)

            time.sleep(config.interval_seconds)

    except KeyboardInterrupt:
        print()
        print()
        print("Stopped by user.")
    finally:
        if position_log:
            position_log.close()
        win32file.CloseHandle(handle)

if __name__ == "__main__":
    main()
