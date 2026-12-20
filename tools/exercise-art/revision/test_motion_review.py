"""Regression checks for the r4 pose corrections, using synthetic QA samples."""

import math
from unittest import TestCase

from highlight_mix import gains, verify
from pose_review import supports, tracked_walk


class MotionReview(TestCase):
    def walk(self):
        rows = []
        for n in range(90):
            feet = [0.0, 0.0]
            window, phase = divmod(n, 22)
            if window < 4 and 2 <= phase < 19:
                feet[window % 2] = 52.0
            position = 0.21 * math.cos(n * math.pi / 22)
            rows.append(
                {
                    "motion_sample": {
                        "sole_mm": feet,
                        "wrists_above_head_mm": [355.0, 361.0],
                        "foot_y": [position, -position],
                    }
                }
            )
        return rows

    def test_require_four_distinct_steps(self):
        rows = self.walk()
        self.assertEqual(tracked_walk(rows, 2)["steps"], 4)
        for sample in rows[66:]:
            sample["motion_sample"]["sole_mm"] = [0.0, 0.0]
        with self.assertRaisesRegex(ValueError, "four alternating"):
            tracked_walk(rows, 2)

    def test_unsupported_or_lost_overhead_load(self):
        for attr, bad in (
            ("sole_mm", [50.0, 50.0]),
            ("foot_y", [0.0, 0.0]),
            ("wrists_above_head_mm", [310.0, 120.0]),
        ):
            with self.subTest(attr=attr), self.assertRaises(ValueError):
                rows = self.walk()
                for row in rows if attr == "foot_y" else rows[30:31]:
                    row["motion_sample"][attr] = bad
                tracked_walk(rows, 2)

    def test_all_three_targets_and_continuous_stance(self):
        rows = [{"contact_mm": {"support foot": 0.8}} for _ in range(90)]
        for n in range(3):
            rows[15 + n * 30]["contact_mm"]["mark " + str(n)] = 1.0
        qa = {"frames": rows, "params": {"action": "touch"}}
        self.assertEqual(supports(qa)["support_peak_mm"], 1.0)
        del rows[2]["contact_mm"]["support foot"]
        with self.assertRaises(ValueError):
            supports(qa)
        rows[2]["contact_mm"]["support foot"] = 0.4
        del rows[75]["contact_mm"]["mark 2"]
        with self.assertRaises(ValueError):
            supports(qa)

    def test_kneeling_needs_palms_feet_shins_and_forehead(self):
        contacts = {f"mat.{part}.{side}": 0.3 for part in ("hand", "foot", "leg") for side in "LR"}
        rows = [{"contact_mm": contacts.copy()} for _ in range(90)]
        rows[30]["contact_mm"]["mat.head"] = 2.0
        qa = {"frames": rows, "params": {"action": "child"}}
        self.assertEqual(supports(qa)["support_peak_mm"], 2.0)
        for label in ("mat.foot.L", "mat.hand.R", "mat.head"):
            val = rows[30]["contact_mm"].pop(label)
            with self.assertRaises(ValueError):
                supports(qa)
            rows[30]["contact_mm"][label] = val

    def test_bilateral_brace_and_cross_fade(self):
        self.assertEqual(gains("L", 0.35, "brace"), (1, 1))
        self.assertEqual(gains("L", 1.0, "opposite"), (0.0, 1.0))
        self.assertEqual(gains("L", 0.0, "active"), gains("R", 0.0, "active"))
        for bad in (math.nan, 1.1, -0.3):
            with self.assertRaises(ValueError):
                gains("R", bad, "active")
        sides = ["L"] * 22 + ["R"] * 46 + ["L"] * 22
        drives = [min(1.0, abs(i - 21.5) / 12, abs(i - 67.5) / 12) for i in range(90)]
        samples = [{"back": gains(s, d, "active"), "core": [1.0, 1.0]} for s, d in zip(sides, drives)]
        qa = {
            "frame_sides": sides,
            "frame_strength": drives,
            "weights": {"back": 1.0, "core": 0.5},
            "region_gains_LR": samples,
        }
        self.assertLess(verify(qa, {"core": "brace"}), 0.1)
        samples[23]["back"] = [0.0, 0.0]
        with self.assertRaises(ValueError):
            verify(qa, {"core": "brace"})
