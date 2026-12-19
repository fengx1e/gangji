"""Synthetic regression tests. No private handoff and no Blender installation needed."""

from math import pi, sin, cos
from unittest import TestCase

from pose_review import decline_lock, observe, supports, tire_pivot


class ReviewTests(TestCase):
    def setUp(self):
        self.frames = [
            dict(
                frame=i + 1,
                travel=i / 89,
                drift_mm=0.01,
                contact_mm={
                    f"{part}.{side}": 1.2 for part in ("knee", "shin", "instep") for side in ("L", "R")
                },
                joints={"knee_L": 103, "knee_R": 103},
            )
            for i in range(90)
        ]

    def test_knees_and_insteps_on_both_sides_all_frames(self):
        self.assertEqual(decline_lock(self.frames)["instep_mm"], 1.2)
        for part in ("knee.R", "instep.R", "shin.L"):
            self.frames[58]["contact_mm"][part] = 5.1
            with self.assertRaises(ValueError):
                decline_lock(self.frames)
            self.frames[58]["contact_mm"][part] = 1.2
        del self.frames[33]["contact_mm"]["instep.L"]
        with self.assertRaises(ValueError):
            decline_lock(self.frames)

    def test_toe_support_or_sliding_is_not_a_knee_hook(self):
        for frame in self.frames:
            frame["joints"]["knee_R"] = 14
        with self.assertRaises(ValueError):
            decline_lock(self.frames)
        for frame in self.frames:
            frame["joints"]["knee_R"] = 103
        self.frames[78]["drift_mm"] = 1.1
        with self.assertRaises(ValueError):
            decline_lock(self.frames)
        with self.assertRaises(ValueError):
            decline_lock(self.frames[:45])

    def test_neither_hand_may_lose_contact(self):
        data = dict(params={"action": "bow"}, frames=self.frames, exercise="test")
        for row in self.frames:
            row["contact_mm"].update({"hand / ankle.L": 4.1, "hand / ankle.R": 3.8})
        self.assertEqual(observe(data, {"adapter": "flow", "support_revision": 1})["support_peak_mm"], 4.1)
        del self.frames[44]["contact_mm"]["hand / ankle.L"]
        with self.assertRaises(ValueError):
            supports(data)

    def test_tire_rotates_around_fixed_rim(self):
        for row in self.frames:
            angle = 0.11 + min(1, row["travel"] / 0.782) * pi
            row["motion_sample"] = {
                "angle": angle,
                "contact_y": -0.86,
                "center_y": -0.86 + 0.552 * cos(angle) + 0.135 * sin(angle),
                "center_z": 0.552 * abs(sin(angle)) + 0.135 * abs(cos(angle)),
            }
        self.assertEqual(tire_pivot(self.frames)["pivot_error_mm"], 0)
        self.frames[55]["motion_sample"]["center_y"] += 0.004
        self.frames[55]["motion_sample"]["contact_y"] += 0.004
        with self.assertRaises(ValueError):
            tire_pivot(self.frames)
        for frame in self.frames:
            frame["motion_sample"] = self.frames[0]["motion_sample"].copy()
        with self.assertRaises(ValueError):
            tire_pivot(self.frames)
