"""Local regression tests for camera data and the visibility gate, without Blender."""

import json
import tempfile
import unittest
from pathlib import Path

from framing import read_camera
from verify_batch import (
    check_pose_landmarks,
    check_primary_pixels,
    check_support_contacts,
)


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

    def test_diagonal_reach(self):
        c = {
            x: 0.2
            for x in (
                "diagonal support",
                "ground / hand.L",
                "ground / leg.R",
                "wrist / shoulder level.R",
                "ankle / hip level.L",
            )
        }
        r = {"frame": 27, "travel": 1.0, "contact_mm": c}
        q = {"params": {"core_variant": "bird_dog"}, "frames": [r]}
        check_pose_landmarks(q)
        c["ankle / hip level.L"] = 11.0
        with self.assertRaisesRegex(ValueError, "reach"):
            check_pose_landmarks(q)

    def test_decline_pad_and_post(self):
        c = {
            "occiput / support": 0.4,
            "pelvis / bench seat": 0.3,
            "roller.L": 0.7,
            "roller.R": 0.4,
            **{f"bench joint {i}": 0 for i in range(10)},
        }
        p = {
            "arm_path": "horizontal",
            "body_setup": "supine",
            "support": "bench_back",
            "bench_incline": "decline",
        }
        r = {"frame": 18, "contact_mm": c}
        check_support_contacts(p, [r])
        c["roller.L"] = 3
        with self.assertRaisesRegex(ValueError, "bench support"):
            check_support_contacts(p, [r])
        c["roller.L"] = 0.5
        c["bench joint 7"] = 0.2
        with self.assertRaisesRegex(ValueError, "Disconnected"):
            check_support_contacts(p, [r])

    def test_support_on_both_sides(self):
        c = {
            label + "." + s: 0.5
            for s in "LR"
            for label in (
                "toe grip",
                "toe thumb",
                "toe index",
                "toe middle",
                "elbow guide",
            )
        }
        row = {"frame": 38, "contact_mm": c, "travel": 1}
        check_support_contacts({}, [row], True)
        del c["toe thumb.R"]
        with self.assertRaisesRegex(ValueError, "toe hold"):
            check_support_contacts({}, [row], True)
        p = {"arm_path": "horizontal", "body_setup": "supine", "support": "bench_back"}
        c["chest_pad"] = 0.3
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            check_support_contacts(p, [row])
        c["occiput / support"] = 1.0
        check_support_contacts(p, [row])
        check_support_contacts(
            dict(p, support="both_hands_bar"), [dict(row, contact_mm={})]
        )
