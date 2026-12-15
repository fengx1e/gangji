"""Local regression tests for camera data and the visibility gate, without Blender."""

import json
import tempfile
import unittest
from pathlib import Path

from framing import read_camera
from PIL import Image
from verify_batch import (
    check_highlights,
    check_picture_margin,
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

    def test_app_margin_checks_all_edges_and_allows_soft_shadows(self):
        for edge, xy in (
            ("bottom", (180, 352)),
            ("top", (180, 7)),
            ("left", (0, 179)),
            ("right", (359, 179)),
        ):
            with self.subTest(edge=edge):
                layer = Image.new("L", (360, 360), 249)
                layer.putpixel((0, 0), 196)
                layer.putpixel((8, 351), 0)
                check_picture_margin(layer, 13)
                layer.putpixel(xy, 195)
                with self.assertRaisesRegex(ValueError, f"Frame 13.*{edge} margin"):
                    check_picture_margin(layer, 13)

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

    def test_clasp_all_fingertips(self):
        c = {f"clasp tip {j}": 0.1 for j in range(1, 6)}
        c.update({"palms": 0.1, "floor tap": 1.3})
        q = {
            "params": {"core_variant": "russian_twist", "equipment": "bodyweight"},
            "frames": [
                {"contact_mm": dict(c), "travel": u, "frame": i}
                for i, u in enumerate((0, 1, 0, -1))
            ],
        }
        check_pose_landmarks(q)
        q["frames"][2]["contact_mm"]["clasp tip 5"] = 3.7
        with self.assertRaisesRegex(ValueError, "clasp"):
            check_pose_landmarks(q)
        q["frames"][2]["contact_mm"]["clasp tip 5"] = 0.1
        del q["frames"][3]["contact_mm"]["floor tap"]
        with self.assertRaisesRegex(ValueError, "floor touch"):
            check_pose_landmarks(q)

    def test_seated_twist_contralateral_emphasis(self):
        from types import SimpleNamespace

        weights = {"obliques": 1, "abs": 0.5}
        ex = SimpleNamespace(
            weights=weights,
            unilateral=False,
            motion="",
            params={"core_variant": "russian_twist", "limb_mode": "alternating"},
        )
        t = [min(1, i / 12, (44 - i) / 12) for i in range(45)]
        travel = t + [-x for x in t]
        x = [min(1.0, abs(u) / 0.42) for u in travel]
        q = {
            "weights": weights,
            "frame_sides": ["R"] * 45 + ["L"] * 44 + ["R"],
            "frames": [{"travel": u} for u in travel],
            "materials": {
                "R": {"R": weights, "L": {"abs": 0.5}},
                "L": {"L": weights, "R": {"abs": 0.5}},
            },
            "frame_strength": [1.0] * 90,
            "opposite_strength": [1 - y * y * (3 - 2 * y) for y in x],
        }
        check_highlights(ex, q)
        q["opposite_strength"][67] = 0.5
        with self.assertRaisesRegex(ValueError, "highlight easing"):
            check_highlights(ex, q)
        q["opposite_strength"][67] = 0.0
        q["frame_sides"][22] = "L"
        with self.assertRaisesRegex(ValueError, "active side"):
            check_highlights(ex, q)

    def test_calf_setup_tracks_dumbbell_count(self):
        p = {"body_setup": "standing", "limb_mode": "unilateral", "load_count": 1}
        c = {"brace": 1.0, "grip_center.L": 0.0, "grip_surface.L": 1.0, "step.L": 1.0}
        r = {"contact_mm": c, "penetration_mm": {}}
        q = {
            "motion": "踝部屈伸",
            "asset_group": "dumbbells",
            "params": p,
            "frames": [r],
        }
        check_pose_landmarks(q)
        p["load_count"] = 2
        with self.assertRaisesRegex(ValueError, "load count"):
            check_pose_landmarks(q)
        del c["brace"], c["step.L"]
        c.update(
            {
                "foot.L": 1.0,
                "grip_center.R": 0.0,
                "grip_surface.R": 1.0,
                "ankle brace": 1.2,
            }
        )
        with self.assertRaisesRegex(ValueError, "stance ankle"):
            check_pose_landmarks(q)
        r["penetration_mm"] = {
            "free foot / stance leg": 0.03,
            "free foot / stance foot": 0,
            "crossed legs": 0,
        }
        check_pose_landmarks(q)
        r["penetration_mm"]["crossed legs"] = 5.5
        with self.assertRaisesRegex(ValueError, "stance ankle"):
            check_pose_landmarks(q)

    def test_loaded_foot_clamp(self):
        row = {
            "contact_mm": {"instep / shaft.L": 1, "instep / shaft.R": 0.6},
            "penetration_mm": {"loaded leg pair": 1, "loaded foot pair": 0},
        }
        q = {
            "motion": "悬垂/撑架举腿",
            "params": {"load_position": "suspended", "equipment": "parallel_bars"},
            "frames": [row],
        }
        check_pose_landmarks(q)
        row["contact_mm"]["instep / shaft.R"] = 8.7
        with self.assertRaisesRegex(ValueError, "foot clamp"):
            check_pose_landmarks(q)
        row["contact_mm"]["instep / shaft.R"] = 0.4
        row["penetration_mm"]["loaded leg pair"] = 6.6
        with self.assertRaisesRegex(ValueError, "leg clearance"):
            check_pose_landmarks(q)

    def test_support_contacts_at_both_ends(self):
        for params, labels, limit in (
            (
                {"upper_variant": "concentration"},
                ["elbow / inner thigh", "brace / free hand", "brace / fingers"],
                2,
            ),
            (
                {"equipment": "dumbbell", "load_position": "thigh"},
                ["thigh.L", "thigh.R"],
                2,
            ),
            (
                {"equipment": "dumbbell", "leg_shape": "figure_four"},
                ["figure four / ankle"],
                2,
            ),
            (
                {
                    "equipment": "dumbbell",
                    "body_setup": "standing",
                    "upper_variant": "preacher",
                },
                ["elbow pad", "distal arm / preacher"],
                4,
            ),
            (
                {
                    "equipment": "cable",
                    "body_setup": "standing",
                    "upper_variant": "preacher",
                },
                ["upper arm / preacher", "distal arm / preacher"],
                4,
            ),
        ):
            for name in labels:
                with self.subTest(contacts=labels, part=name):
                    row = {"frame": 1, "contact_mm": dict.fromkeys(labels, limit)}
                    check_support_contacts(params, [row])
                    bound = 4 if name == "brace / fingers" else limit
                    for value in (bound + 0.01, -0.001, float("nan"), None):
                        bad = dict(row["contact_mm"])
                        if value is None:
                            del bad[name]
                        else:
                            bad[name] = value
                        with self.assertRaises(ValueError):
                            check_support_contacts(
                                params, [row, {"frame": 9, "contact_mm": bad}]
                            )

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

    def test_straight_legs_and_dorsiflexion(self):
        params = {
            "equipment": "dumbbell",
            "lower_variant": "dorsiflexion",
            "body_setup": "seated",
            "leg_shape": "straight",
        }
        contacts = {"chest_pad": 2}
        for side in "LR":
            contacts.update(
                {"foot." + side: 0.3, side + " bell": 1.4, "palm / thigh." + side: 1.5}
            )
        rows = [
            {
                "frame": f,
                "travel": t,
                "joints": {"knee_L": 11.5, "knee_R": 11.5},
                "contact_mm": contacts.copy(),
                "motion_sample": {
                    "toe_z_mm.L": 65 + 110 * t,
                    "toe_z_mm.R": 65 + 110 * t,
                },
            }
            for f, t in ((1, 0), (19, 0.5), (38, 1), (90, 0))
        ]
        check_support_contacts(params, rows)
        for index, group, key, invalid in (
            (1, "joints", "knee_R", 72),
            (1, "contact_mm", "foot.R", 2),
            (1, "contact_mm", "L bell", 6),
            (2, "motion_sample", "toe_z_mm.L", 65),
            (2, "contact_mm", "palm / thigh.R", 3),
        ):
            with self.subTest(key):
                prior = rows[index][group][key]
                rows[index][group][key] = invalid
                with self.assertRaises(ValueError):
                    check_support_contacts(params, rows)
                rows[index][group][key] = prior
        cuff = {
            "equipment": "cable",
            "attachment": "ankle_cuff",
            "leg_shape": "straight",
        }
        rows[1]["joints"]["knee_R"] = 89
        check_support_contacts(cuff, rows)
        rows[1]["joints"]["knee_L"] = 30
        with self.assertRaisesRegex(ValueError, "Straight leg"):
            check_support_contacts(cuff, rows)

    def test_hip_load_alignment(self):
        params = {
            "equipment": "dumbbell",
            "load_position": "hips",
            "leg_shape": "figure_four",
        }
        metrics = {"support_hip_x_mm": 103, "bell_x_mm": 104, "bell_minus_hip_y_mm": 18}
        row = {
            "frame": 7,
            "contact_mm": {
                "hip / weight": 0.6,
                "figure four / ankle": 0.5,
                "grip_surface.L": 2.5,
                "grip_surface.R": 1.6,
            },
            "motion_sample": metrics,
        }
        check_support_contacts(params, [row])
        metrics["bell_x_mm"] = 0
        with self.assertRaisesRegex(ValueError, "pelvic"):
            check_support_contacts(params, [row])
        params["leg_shape"] = "bent_knee"
        check_support_contacts(params, [row])
        metrics["bell_minus_hip_y_mm"] = 109
        with self.assertRaisesRegex(ValueError, "pelvic"):
            check_support_contacts(params, [row])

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
