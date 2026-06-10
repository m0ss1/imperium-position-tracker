# Phase 3 Plan 02 Summary: Continuous Nearby Entity Tracker

## Goal

Detect nearby CoverAO entity/NPC coordinate slots in real time without rescanning all memory every frame.

## Result

Added continuous tracking mode:

```powershell
python track_position_ce.py --preset coverao --track-entities --radius 18 --hz 10
```

The mode performs one initial table discovery, then reads a fixed slot window around the discovered anchor using the observed `0x5B0` stride.

## Data Flow

1. Read local player coordinates from `CoverAO.exe+54FC68` / `CoverAO.exe+54FC6C`.
2. Run the existing read-only discovery scan to find an entity table candidate.
3. Read slots around the discovered anchor at the requested refresh rate.
4. Keep slots that match:
   - marker at `slot - 8` = `0x01000000`
   - kind at `slot - 4` = `3` or `4`
   - valid integer X/Y at `slot` and `slot + 4`
5. Filter by radius using tile distance: `max(abs(dx), abs(dy))`.
6. Re-discover if several consecutive frames return no nearby slots.

## Live Verification

Command-equivalent limited verification read three frames from CoverAO:

- Attached to `CoverAO.exe` PID `3336`
- Discovery anchor during latest run: `0x03645AD8`
- Stride: `0x5B0`
- Player: `(59,65)`

Repeated frame output included:

- slot `6` = `(58,65)`, distance `1`, kind `3`, detail `30`
- slot `7` = `(60,65)`, distance `1`, kind `3`, detail `32`

This matches the NPCs visible immediately left and right of the player.

Follow-up name discovery:

- The visible moving wolf did not expose its name directly inside the entity slot.
- Searching memory found `Lobo` strings, but they were mostly static resources or global text tables.
- Live movement sampling showed nearby moving entities with `detail=14`; `kind` alternated between `3` and `4`.
- The tracker now labels `detail=14` as `Lobo`.

Example verified tracker output:

```text
slot 09  Lobo         (71, 82)  dist=14  kind=3 detail=14
slot 31  Lobo         (54, 86)  dist=16  kind=4 detail=14
slot 11  Lobo         (75, 76)  dist=18  kind=4 detail=14
```

## Tests

Added unit coverage for:

- `--track-entities` and `--radius` argument parsing.
- Chebyshev/tile-radius entity filtering.
- Live frame formatting.
- Lua tracking code generation from a discovered anchor.
- Known entity name resolution for `detail=14 -> Lobo`.

## Next Step

Walk through several nearby areas and observe whether slots enter/leave consistently. When another player is online, validate whether visible player entities use the same slot layout and whether `kind` or `detail` distinguishes players from NPCs.
