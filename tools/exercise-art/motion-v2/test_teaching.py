"""Tests for real-time cue parsing and contact-preserving re-timing."""

import unittest

from teaching import plan, prescriptions


def example(down_first=False):
    frames = []
    for f in range(1, 91):
        t = max(0, min((f - 1) / 37, 1, (83 - f) / 37))
        elbow = 15 + 110 * (t if down_first else 1 - t)
        frames.append({"frame": f, "travel": t, "joints": {"elbow_L": elbow}})
    return {"frames": frames, "passed": True, "params": {}, "motion": "卧姿推举"}


class TeachingTest(unittest.TestCase):
    def test_two_clocks_one_clause(self):
        timing = plan(example(), ["顶端停1秒后用2–3秒慢慢下放。"])
        self.assertEqual(timing["phase_frames"], [37, 30, 75, 7])
        self.assertEqual(sorted(set(timing["source_frames"])), list(range(1, 91)))
        self.assertEqual(timing["source_frames"], sorted(timing["source_frames"]))
        self.assertEqual(
            [s["source"] for s in timing["segments"]], [[38, 46], [47, 83]]
        )

    def test_condition_uses_prefix(self):
        self.assertEqual(
            [t.hold for t in prescriptions(["保持正握用2–3秒慢慢下放", "停1秒后还原"])],
            [False, True],
        )
        with self.assertRaisesRegex(ValueError, "Invalid timing"):
            list(prescriptions(["停3–2秒"]))

    def test_press_uses_measured_elbows(self):
        for down, expected in [(True, [75, 9, 37, 7]), (False, [37, 9, 75, 7])]:
            timing = plan(example(down), ["用2–3秒下降。"])
            self.assertEqual(timing["phase_frames"], expected)

    def test_pronation_not_slowed(self):
        rep = example()
        rep.update(motion="弯举", params={"grip": "rotating"})
        seq = plan(rep, ["保持正握用2–3秒慢慢下放。"])
        self.assertEqual(seq["phase_frames"], [30, 17, 75, 14])
        self.assertEqual(seq["source_frames"][:47], list(range(1, 48)))
        self.assertEqual(seq["source_frames"][-14:], list(range(77, 91)))

    def test_both_sides(self):
        rep = example()
        rep.update(motion="卷腹", params={"upper_variant": "cross_body"})
        seq = plan(rep, ["停1秒。"])
        self.assertEqual([c[1] for c in seq["cycles"]], [30, 30])
        for f in [13, 57]:
            self.assertEqual(seq["source_frames"].count(f), 30)

    def test_measured_plateau(self):
        rep = example()
        for row in rep["frames"]:
            f = row["frame"]
            row["travel"] = max(0, min(1, (f - 1) / 24, (89 - f) / 34))
        seq = plan(rep, ["停1秒再还原。"])
        self.assertEqual(seq["source_frames"], list(range(1, 91)))
        self.assertEqual(seq["segments"][0]["source"], [25, 55])
        self.assertEqual(plan(rep, [])["segments"], [])
        rep["passed"] = False
        with self.assertRaisesRegex(ValueError, "verified"):
            plan(rep, [])

    def test_distinguish_pause_from_switch(self):
        rep = example()
        for row in rep["frames"]:
            f = row["frame"]
            row["travel"] = (f - 1) / 89
            row["joints"]["knee_R"] = 110 if 35 <= f <= 67 else 14
        timing = plan(rep, ["姿势稳住1–2秒。"])
        self.assertEqual(timing["phase_frames"], [34, 33, 23, 0])
        self.assertEqual(len(timing["source_frames"]), 90)
