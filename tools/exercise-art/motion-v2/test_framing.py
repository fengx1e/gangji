"""Local regression tests for camera data and the visibility gate, without Blender."""

import json
import tempfile
import unittest
from pathlib import Path

from framing import read_camera
from verify_batch import check_primary_pixels


class FramingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.plan = Path(tmp.name) / "sample.json"
        self.shot = {
            "direction": [0, -1, 0],
            "target": [0, 0, 1],
            "distance": 4.5,
            "lens": 68,
        }
        self.report = {"weights": {"primary": 1}, "frame_strength": [1.0] * 90}

    def test_fixed_shot_and_default(self):
        self.plan.write_text(json.dumps({"sample": self.shot}), encoding="utf-8")
        self.assertEqual(read_camera(self.plan, "sample"), self.shot)
        self.assertIsNone(read_camera(self.plan, "missing"))
        self.assertIsNone(read_camera(None, "sample"))

    def test_invalid_shot(self):
        for patch in (
            {"direction": [0, 0, 0]},
            {"distance": float("nan")},
            {"lens": True},
            {"target": [1, 2]},
            {"motion": {}},
            {"distance": 0},
        ):
            with self.subTest(patch=patch):
                self.plan.write_text(
                    json.dumps({"sample": {**self.shot, **patch}}), encoding="utf-8"
                )
                with self.assertRaises(ValueError):
                    read_camera(self.plan, "sample")

    def test_primary_hidden_or_flashes(self):
        for count in ([0] * 90, [18] * 90, [85] * 29 + [0] * 61):
            with self.assertRaisesRegex(ValueError, "obscured"):
                check_primary_pixels(count, self.report)
        check_primary_pixels([42] * 30 + [0] * 60, self.report)

    def test_intentional_fade_and_empty_weights(self):
        self.report["frame_strength"] = [0] * 15 + [1] * 60 + [0] * 15
        check_primary_pixels([0] * 15 + [64] * 20 + [0] * 55, self.report)
        self.report["weights"] = {}
        check_primary_pixels([0] * 90, self.report)
