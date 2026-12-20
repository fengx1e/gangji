"""Small, self-contained negative checks for the R4 packaging and drive gates."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from assemble import direction, verify_webp, within
from directions import channels
from gear_checks import validate_activity


def fixture():
    frames = []
    for i in range(90):
        u = min(i, 89-i) / 44
        frames.append({"travel": u, "motion_sample": {"lift_mm": 160*u},
                       "joints": {"elbow_L": 12 + 65*u}})
    return {"exercise": "fixture", "params": {"limb_mode": "bilateral"}, "frames": frames}


class DirectionTest(unittest.TestCase):
    def test_nominal(self):
        result = direction(fixture(), "row", None)
        self.assertEqual(result["stroke_mm"], {"stack": 160})
        self.assertEqual(result["to_deg"], 77)

    def test_reversed_load(self):
        qa = fixture()
        for f in qa["frames"]:
            f["motion_sample"]["lift_mm"] *= -1
        with self.assertRaisesRegex(ValueError, "wrong way"):
            direction(qa, "row", None)

    def test_wrong_joint(self):
        with self.assertRaisesRegex(ValueError, "Joint action"):
            direction(fixture(), "press", None)

    def test_open_loop(self):
        qa = fixture()
        qa["frames"][-1]["motion_sample"]["lift_mm"] = 11
        with self.assertRaisesRegex(ValueError, "Incomplete loop"):
            direction(qa, "row", None)

    def test_equal_sum_cannot_mask_idle_arm(self):
        samples = [{"L": 0, "R": 0}, {"L": 119, "R": 41}]
        for mode in ("bilateral", "unilateral"):
            with self.assertRaisesRegex(ValueError, "Independent load"):
                channels("fixture", mode, samples, [0., 1.])

    def test_alternating_side(self):
        samples = [{"L": 0, "R": 0}, {"L": 160, "R": 0}, {"L": 0, "R": 161}]
        self.assertEqual(channels("fixture", "alternating", samples, [0., 1., -1.])["channels"], 2)
        with self.assertRaisesRegex(ValueError, "working arm"):
            channels("fixture", "alternating", samples, [0., -1., 1.])

    def test_multiple_plates_on_a_single_arm(self):
        stroke = {"L/front": 182., "L/rear": 182., "R/front": 0., "R/rear": 0.}
        validate_activity("unilateral", stroke, {})
        for k, bad in (("L/front", 0.), ("R/front", 182.), ("R/rear", 3.)):
            with self.assertRaises(ValueError):
                validate_activity("unilateral", {**stroke, k: bad}, {})

    def test_unstable_sampling(self):
        qa = fixture()
        qa["frames"][11]["motion_sample"]["lift_mm"] = float("nan")
        with self.assertRaisesRegex(ValueError, "Incomplete loop"):
            direction(qa, "row", None)
        with self.assertRaisesRegex(ValueError, "90 frames"):
            direction(dict(qa, frames=qa["frames"][:-1]), "row", None)


class PackageTest(unittest.TestCase):
    def test_fake_frame_markers(self):
        payload = b"WEBP" + b"ANMF" * 90
        with self.assertRaises(ValueError):
            verify_webp(b"RIFF" + len(payload).to_bytes(4, "little") + payload, "missing header")

    def test_outside_root(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name).resolve()
            sub = folder / "primary"
            sub.mkdir()
            (folder / "media.webp").touch()
            with self.assertRaises(ValueError):
                within(sub, "../media.webp")


if __name__ == "__main__":
    unittest.main()
