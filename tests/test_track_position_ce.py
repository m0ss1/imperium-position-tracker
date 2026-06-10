import unittest
from unittest.mock import patch


with patch.dict("sys.modules", {"win32file": object(), "pywintypes": object()}):
    import track_position_ce


class TrackPositionCePresetTests(unittest.TestCase):
    def test_coverao_preset_uses_discovered_module_offsets(self):
        preset = track_position_ce.PRESETS["coverao"]

        self.assertEqual(preset.process_name, "CoverAO.exe")
        self.assertEqual(preset.x_address, "CoverAO.exe+54FC68")
        self.assertEqual(preset.y_address, "CoverAO.exe+54FC6C")

    def test_build_config_uses_preset_and_allows_address_overrides(self):
        args = track_position_ce.parse_args([
            "--preset", "coverao",
            "--x-address", "CoverAO.exe+1234",
            "--y-address", "CoverAO.exe+5678",
            "--hz", "20",
        ])

        config = track_position_ce.build_config(args)

        self.assertEqual(config.process_name, "CoverAO.exe")
        self.assertEqual(config.x_address, "CoverAO.exe+1234")
        self.assertEqual(config.y_address, "CoverAO.exe+5678")
        self.assertEqual(config.interval_seconds, 0.05)

    def test_parse_args_accepts_track_entities_and_radius_alias(self):
        args = track_position_ce.parse_args([
            "--preset", "coverao",
            "--track-entities",
            "--radius", "18",
            "--hz", "10",
        ])

        self.assertTrue(args.track_entities)
        self.assertEqual(args.entity_radius, 18)
        self.assertEqual(args.hz, 10)

    def test_parse_args_accepts_csv_path(self):
        args = track_position_ce.parse_args([
            "--preset", "coverao",
            "--csv", "session.csv",
        ])

        self.assertEqual(args.csv, "session.csv")

    def test_parse_args_csv_defaults_to_none(self):
        args = track_position_ce.parse_args(["--preset", "coverao"])

        self.assertIsNone(args.csv)


class TrackPositionCeEntityDiscoveryTests(unittest.TestCase):
    def test_parse_entity_scan_output_reads_local_and_slots(self):
        output = "\n".join([
            "local\t59\t65\t0x0094FC68\t0x0094FC6C",
            "table\t0x03647CF8\t0x5B0\t7",
            "slot\t0\t0x03647CF8\t58\t65\t3\t30\t4",
            "slot\t1\t0x036482A8\t60\t65\t3\t32\t4",
            "ignored\tline",
        ])

        result = track_position_ce.parse_entity_scan_output(output)

        self.assertEqual(result.local_x, 59)
        self.assertEqual(result.local_y, 65)
        self.assertEqual(result.table_anchor, "0x03647CF8")
        self.assertEqual(result.stride, "0x5B0")
        self.assertEqual(len(result.slots), 2)
        self.assertEqual(result.slots[0].address, "0x03647CF8")
        self.assertEqual(result.slots[0].position, (58, 65))
        self.assertEqual(result.slots[1].position, (60, 65))

    def test_format_entity_scan_result_shows_local_and_slots(self):
        result = track_position_ce.EntityScanResult(
            local_x=59,
            local_y=65,
            local_x_address="0x0094FC68",
            local_y_address="0x0094FC6C",
            table_anchor="0x03647CF8",
            stride="0x5B0",
            neighbor_count=7,
            slots=[
                track_position_ce.EntitySlot(
                    index=0,
                    address="0x03647CF8",
                    x=58,
                    y=65,
                    kind=3,
                    detail=30,
                    confidence=4,
                ),
            ],
        )

        formatted = track_position_ce.format_entity_scan_result(result)

        self.assertIn("Local player: (59, 65)", formatted)
        self.assertIn("Candidate table: 0x03647CF8 stride 0x5B0", formatted)
        self.assertIn("slot 00", formatted)
        self.assertIn("(58, 65)", formatted)


class TrackPositionCeEntityTrackingTests(unittest.TestCase):
    def test_resolve_entity_name_uses_discovered_detail_mapping(self):
        slot = track_position_ce.EntitySlot(0, "0x1", 57, 70, 3, 14, 0)

        self.assertEqual(track_position_ce.resolve_entity_name(slot), "Lobo")

    def test_filter_nearby_slots_uses_tile_radius(self):
        slots = [
            track_position_ce.EntitySlot(0, "0x1", 58, 65, 3, 30, 4),
            track_position_ce.EntitySlot(1, "0x2", 48, 68, 3, 42, 4),
            track_position_ce.EntitySlot(2, "0x3", 30, 65, 3, 14, 4),
        ]

        nearby = track_position_ce.filter_nearby_slots(slots, 59, 65, radius=11)

        self.assertEqual([slot.address for slot in nearby], ["0x1", "0x2"])
        self.assertEqual(nearby[0].distance, 1)
        self.assertEqual(nearby[1].distance, 11)

    def test_format_entity_tracking_frame_shows_nearby_entities(self):
        frame = track_position_ce.EntityScanResult(
            local_x=59,
            local_y=65,
            local_x_address="0x0094FC68",
            local_y_address="0x0094FC6C",
            table_anchor="0x03646638",
            stride="0x5B0",
            neighbor_count=0,
            slots=[
                track_position_ce.EntitySlot(
                    index=4,
                    address="0x03647CF8",
                    x=58,
                    y=65,
                    kind=3,
                    detail=14,
                    confidence=0,
                    distance=1,
                ),
            ],
        )

        formatted = track_position_ce.format_entity_tracking_frame(frame, radius=18)

        self.assertIn("Player: (59, 65)", formatted)
        self.assertIn("Nearby entities within 18 tiles", formatted)
        self.assertIn("Lobo", formatted)
        self.assertIn("slot 04", formatted)
        self.assertIn("dist=1", formatted)

    def test_build_entity_tracking_lua_reads_from_discovered_anchor(self):
        args = track_position_ce.parse_args(["--preset", "coverao"])
        config = track_position_ce.build_config(args)

        lua = track_position_ce.build_entity_tracking_lua(
            config,
            table_anchor="0x03646638",
            stride="0x5B0",
            radius=18,
            limit=20,
            slot_window=32,
        )

        self.assertIn("0x03646638", lua)
        self.assertIn("local radius = 18", lua)
        self.assertIn("local slotWindow = 32", lua)
        self.assertIn("'slot'", lua)


class _RecordingLogger:
    def __init__(self):
        self.player_rows = []
        self.entity_rows = []

    def log_player(self, x, y):
        self.player_rows.append((x, y))

    def log_entity(self, slot, name, x, y, distance, kind, detail):
        self.entity_rows.append((slot, name, x, y, distance, kind, detail))


class TrackPositionCeCsvLoggingTests(unittest.TestCase):
    def test_log_player_sample_skips_failed_reads(self):
        logger = _RecordingLogger()

        self.assertTrue(track_position_ce.log_player_sample(logger, 59, 65))
        self.assertFalse(track_position_ce.log_player_sample(logger, "???", 65))
        self.assertFalse(track_position_ce.log_player_sample(logger, 59, "???"))

        self.assertEqual(logger.player_rows, [(59, 65)])

    def test_log_tracking_frame_writes_player_and_entities(self):
        logger = _RecordingLogger()
        frame = track_position_ce.EntityScanResult(
            local_x=59,
            local_y=65,
            local_x_address="0x0094FC68",
            local_y_address="0x0094FC6C",
            table_anchor="0x03645AD8",
            stride="0x5B0",
            neighbor_count=0,
            slots=[
                track_position_ce.EntitySlot(
                    index=7,
                    address="0x03647CF8",
                    x=60,
                    y=65,
                    kind=3,
                    detail=14,
                    confidence=0,
                    distance=1,
                ),
                track_position_ce.EntitySlot(
                    index=9,
                    address="0x036482A8",
                    x=62,
                    y=66,
                    kind=4,
                    detail=30,
                    confidence=0,
                    distance=None,
                ),
            ],
        )

        track_position_ce.log_tracking_frame(logger, frame)

        self.assertEqual(logger.player_rows, [(59, 65)])
        self.assertEqual(
            logger.entity_rows,
            [
                (7, "Lobo", 60, 65, 1, 3, 14),
                (9, "", 62, 66, 3, 4, 30),
            ],
        )

    def test_log_tracking_frame_skips_player_row_without_local_position(self):
        logger = _RecordingLogger()
        frame = track_position_ce.EntityScanResult(
            local_x=None,
            local_y=None,
            local_x_address="?",
            local_y_address="?",
            table_anchor=None,
            stride=None,
            neighbor_count=0,
            slots=[],
        )

        track_position_ce.log_tracking_frame(logger, frame)

        self.assertEqual(logger.player_rows, [])
        self.assertEqual(logger.entity_rows, [])


if __name__ == "__main__":
    unittest.main()
