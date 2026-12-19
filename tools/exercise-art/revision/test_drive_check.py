"""Offline regression tests for the world-space checks. No scene or private data needed."""
from math import cos, radians, sin
from pathlib import Path
import sys
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "side-stack"))
from load_path import transmission
from drive_check import check


class DriveTests(TestCase):
    def make(self, sample, key="test"):
        return {"exercise": key, "params": {"limb_mode": "bilateral"}, "frames": [
            {"frame": n, "travel": u, "motion_sample": sample(u), "cable_skin_hits": [],
             "sync_mm": 0, "joints": {}}
            for n, u in enumerate((0, 0.5, 1, 0.5, 0), 1)
        ]}

    def test_single_selector_is_fixed_and_faces_the_seat(self):
        def sample(u):
            return {"carriages": 1, "offset_mm": 720, "pin_inward": 1, "lift_mm": 250*u,
                    "drive": "cam", "full_lift_mm": 250, "inputs": {"L": u, "R": u}}
        self.assertEqual(transmission(self.make(sample)["frames"], "bilateral"), 250)
        for field, value in (("carriages", 2), ("offset_mm", -720), ("pin_inward", 0),
                             ("lift_mm", 247), ("inputs", {"L": 1, "R": 0})):
            records = self.make(sample)["frames"]
            records[2]["motion_sample"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                transmission(records, "bilateral")

    def test_alternating_pulldown_has_one_load_and_two_independent_leads(self):
        def sample(u):
            return {"carriages": 1, "offset_mm": 730, "pin_inward": 1, "lift_mm": abs(u)*200,
                    "drive": "differential", "lead_mm": {"L": max(400*u, 0), "R": max(-400*u, 0)}}
        records = self.make(sample)["frames"]
        for f, u in zip(records, (0, 1, 0, -1, 0)):
            f.update(travel=u, motion_sample=sample(u))
        self.assertEqual(transmission(records, "alternating"), 200)
        records[1]["motion_sample"]["lead_mm"]["R"] += 20
        records[1]["motion_sample"]["lift_mm"] += 10
        with self.assertRaises(ValueError):
            transmission(records, "alternating")

    def columns(self, count):
        def sample(u):
            leads = {}
            for i, hand in enumerate("LR"[:count]):
                x = 2*i-1
                dz = (0.64-i*0.25)*u
                leads[hand] = {"exit": [x, 0, 1], "eye": [x, 0.5+dz, 1],
                               "pin": [x, 0, 0.5+dz/count], "lift": dz/count, "ratio": 1/count}
            return {"carriages": count, "bridges": count-1, "leads": leads}
        return self.make(sample)

    def test_single_column_and_crossover(self):
        for count in (1, 2):
            qa = self.columns(count)
            m = check(qa, {"columns": count})
            self.assertEqual(m["stroke_mm_by_hand"]["L"], 640/count)
            qa["frames"][2]["motion_sample"]["carriages"] += 1
            with self.assertRaises(ValueError):
                check(qa, {"columns": count})

    def test_unlinked_crossover_or_disconnected_pin(self):
        for defect in ("pin", "bridge", "ratio", "travel"):
            qa = self.columns(2)
            sample = qa["frames"][2]["motion_sample"]
            lead = sample["leads"]["R"]
            if defect == "bridge":
                sample["bridges"] = 0
            elif defect == "ratio":
                lead["ratio"] = 1
            elif defect == "pin":
                lead["pin"][2] += 0.0011
            else:
                lead["eye"][1] += 0.012
            with self.subTest(defect=defect), self.assertRaises(ValueError):
                check(qa, {"columns": 2})

    def test_opposing_pivots(self):
        for low in (True, False):
            z = 0.19 if low else 1.8
            action = "hammer-strength-v-squat" if low else "pendulum-squat-v-squat"

            def sample(u):
                angle = radians(21)*u
                return {"angle": angle, "pivot": [0, -1.1, z], "radius": 1.1,
                        "hip": [0, -1.1 + 1.1*cos(angle), z-1.1*sin(angle)]}
            qa = self.make(sample, action)
            self.assertEqual(check(qa, {"fix": "pendulum"})["arc_deg"], 21)
            qa["frames"][1]["motion_sample"]["hip"][1] += 0.01
            with self.assertRaises(ValueError):
                check(qa, {"fix": "pendulum"})

    def test_fixed_rail(self):
        def sample(u):
            return {"rails": {k: ([x, 0, 0], [x, 0, 1+u/2]) for k, x in zip("LR", (-1, 1))}}
        qa = self.make(sample)
        self.assertEqual(check(qa, {"fix": "rack"})["stroke_mm"], 500)
        qa["frames"][1]["motion_sample"]["rails"]["L"][1][0] += 0.003
        with self.assertRaises(ValueError):
            check(qa, {"fix": "rack"})

    def test_floating_load_on_idle_link(self):
        def sample(u):
            return {"loads": {
                "L/0": ([0, 0, 0], [0, cos(u), sin(u)]),
                "R/0": ([1, 0, 0], [1, 1, 0])}}
        qa = self.make(sample)
        qa["params"]["limb_mode"] = "unilateral"
        rule = {"fix": "loaded", "design": "press"}
        self.assertEqual(check(qa, rule)["by_load"]["R/0"], 0)
        qa["frames"][1]["motion_sample"]["loads"]["R/0"][1][2] += 0.002
        with self.assertRaises(ValueError):
            check(qa, rule)

    def test_neutral_row_axis(self):
        def sample(u):
            angle = radians(105)*u
            y, z = 0.3*sin(angle), -0.3*cos(angle)
            return {"arms": {k: [[x, 0, 0], [x, y, z], [x, y, z-0.25], [x, 0.5, -0.1]]
                             for k, x in zip("LR", (-0.2, 0.2))},
                    "handles": {k: [0, 1, 0] for k in "LR"}}
        qa = self.make(sample)
        self.assertGreater(check(qa, {"fix": "row_pair"})["elbow_above_mm"], 70)
        qa["frames"][1]["motion_sample"]["handles"]["R"][:] = [0, 0, 1]
        with self.assertRaises(ValueError):
            check(qa, {"fix": "row_pair"})
