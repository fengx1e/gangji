"""Synthetics for the external series planner, bundle audit and promotion rules."""

import copy
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import series_build
import series_input
import series_verify


def fixture():
    row = {
        "name": "test",
        "motion": "test",
        "scene": "clear",
        "unilateral": True,
        "priority": "P2",
    }
    data = SimpleNamespace(
        master={"move": row},
        instructions={"move": dict(row, steps=["start", "finish"])},
        muscles={"move": {}},
    )
    data.muscles["move"]["mf"] = {"arm": 1, "back": 0.5}
    entry = {
        "batch": "P2-07",
        "design": {"family": "test", "rig": "demo", "view": [45, 12]},
        "source": series_input.digest(series_input.source(data, "move")),
    }
    return data, entry


class SeriesTests(unittest.TestCase):
    def test_current_app_ids_and_handoff_names(self):
        catalog = series_verify.read(series_input.ROOT / "plugins/laiyingde-training/server/vendor/catalog.json")
        master = {row["k"]: {"name": row["n"]} for row in catalog["exercises"]}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            overrides = root / "build/work/class_overrides.json"
            overrides.parent.mkdir(parents=True)
            overrides.write_text('{"drop":[]}', encoding="utf8")
            data = SimpleNamespace(root=root, master=master)
            self.assertEqual(set(series_verify.catalog(data)), set(master))
            master["unregistered"] = master.pop("lyd_0060")
            with self.assertRaisesRegex(ValueError, "master keys differ"):
                series_verify.catalog(data)

    def setUp(self):
        self.data, self.item = fixture()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name).resolve()

    def test_plan_preserves_current_instructions_and_weights(self):
        ex = series_input.exercise(self.data, "move", self.item)
        self.assertTrue(ex.unilateral)
        self.assertEqual(ex.params["limb_mode"], "unilateral")
        self.assertEqual(ex.steps, ["start", "finish"])
        self.assertEqual(ex.weights, {"arm": 1, "back": 0.5})

    def test_provenance_covers_steps_and_weights(self):
        for table, field, change in (
            ("instructions", "steps", ["new"]),
            ("muscles", "mf", {}),
            ("master", "scene", "other"),
        ):
            data = copy.deepcopy(self.data)
            getattr(data, table)["move"][field] = change
            with self.subTest(table=table), self.assertRaises(ValueError):
                series_input.exercise(data, "move", self.item)

    def test_empty_weights_and_wrong_priority(self):
        self.data.muscles["move"]["mf"] = {}
        self.item["source"] = series_input.digest(
            series_input.source(self.data, "move")
        )
        self.assertEqual(
            series_input.exercise(self.data, "move", self.item).weights, {}
        )
        for value in ("P3-01", "P1-03", "../other", "P2-01/..", "p2-01"):
            with self.subTest(batch=value), self.assertRaises(ValueError):
                series_input.exercise(self.data, "move", dict(self.item, batch=value))

    def test_plan_validation(self):
        for name, value in (
            ("side", "up"),
            ("hold", 4),
            ("view", [45]),
            ("margin", 181),
            ("view", [float("inf"), 4]),
            ("params", {"load": "?"}),
            ("params", {"load": None}),
        ):
            with self.subTest(field=name), self.assertRaises(ValueError):
                series_input.valid_design(dict(self.item["design"], **{name: value}))

    def test_reject_misleading_keyframes(self):
        for poses in (
            [1, 3, 3],
            [0, 2, 3],
            [1, 3, 2],
            [1, 10, 91],
            [1, True, 3],
            [1, 3],
        ):
            with self.subTest(poses=poses), self.assertRaises(ValueError):
                series_input.valid_design(dict(self.item["design"], poses=poses))
        series_input.valid_design(dict(self.item["design"], poses=[1, 19, 38]))

    def test_ledger_requires_matching_batch_and_complete_coverage(self):
        series_verify.check_members(
            self.data, {"move": self.item}, {"move": {"batch": "P2-07"}}
        )
        for bad in ({}, {"move": {"batch": "P3-07"}}, {"move": {}, "extra": {}}):
            with self.subTest(case=bad), self.assertRaises(ValueError):
                series_verify.check_members(self.data, {"move": self.item}, bad)

    def test_receipt_does_not_cover_missing_or_modified_products(self):
        files = series_build.products("move", False, False)
        for name in files:
            (self.out / name).write_bytes(b"ok")
        info = {
            "plan": series_input.digest(self.item),
            "key": "move",
            "batch": "P2-07",
            "status": "geometry_ok",
            "files": dict.fromkeys(files, 2),
        }

        def valid():
            return series_build.cached_files(self.out, info, "move", self.item, files)

        self.assertTrue(valid())
        (self.out / files[0]).write_bytes(b"different")
        self.assertFalse(valid())
        del info["files"][files[0]]
        self.assertFalse(valid())
        info["files"].clear()
        self.assertFalse(valid())

    def test_only_external_destinations_and_key_matched_clips(self):
        with self.assertRaises(ValueError):
            series_input.external(series_input.ROOT / "render")
        with self.assertRaises(ValueError):
            series_verify.locate(
                self.out, "move", {"media": "../other/move/move-720.mp4"}
            )
        with self.assertRaises(ValueError):
            series_verify.locate(self.out, "move", {"media": "move/wrong.mp4"})
        self.assertEqual(
            series_verify.locate(
                self.out, "move", {"media": "batch/move/move-720.mp4"}
            ),
            self.out / "batch/move",
        )

    def test_modes_cannot_publish_into_one_another(self):
        folders = set()
        for mode in ("sample", "check_only", "require_clean", "draft"):
            args = SimpleNamespace(
                out=self.out,
                sample=mode == "sample",
                check_only=mode == "check_only",
                require_clean=mode == "require_clean",
            )
            folders.add(series_build.group(args, "move", "P2-07"))
        self.assertEqual(len(folders), 4)

    def test_single_arm_material_and_wrong_side(self):
        ex = series_input.exercise(self.data, "move", self.item)
        self.item["design"]["side"] = "R"
        report = {
            "weights": ex.weights,
            "frames": [{"travel": 1}] * 90,
            "materials": {"R": {"L": {}, "R": ex.weights}},
            "frame_sides": ["R"] * 90,
            "frame_strength": [1] * 90,
        }
        series_verify.material(ex, report, self.item)
        report["materials"]["R"]["L"] = ex.weights
        with self.assertRaises(ValueError):
            series_verify.material(ex, report, self.item)

    def clean_report(self):
        row = {
            "penetration_mm": {"floor": 1},
            "contact_mm": {"foot": 1},
            "drift_mm": 0.4,
        }
        return {
            "mode": "coverage",
            "passed": True,
            "violations": [],
            "summary": {"frames": 90, "loop_matrix_delta": 0},
            "frames": [
                dict(
                    row,
                    frame=f,
                    rotation_step_deg=dict.fromkeys(series_verify.ARM_SEGMENTS, 0.05)
                    if f > 1
                    else {},
                )
                for f in range(1, 91)
            ],
        }

    def test_rotation_evidence_for_each_arm(self):
        for bad in (
            None,
            {},
            {"wrist.L": 22.01},
            {"wrist.R": float("nan")},
            {"upperarm02.R": -1},
        ):
            qa = self.clean_report()
            row = qa["frames"][51]
            if bad:
                row["rotation_step_deg"].update(bad)
            else:
                row["rotation_step_deg"] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                series_verify.frames(qa)

    def test_no_release_for_unchecked_or_failed_frames(self):
        qa = self.clean_report()
        series_verify.frames(qa)
        for item in (
            dict(qa, mode="sample"),
            dict(qa, passed=False),
            dict(qa, frames=qa["frames"][1:]),
            dict(qa, prop_loop_matrix_delta=0.1),
            dict(qa, surface_loop_delta_m=3e-6),
            dict(qa, surface_loop_delta_m=float("nan")),
        ):
            with self.assertRaises(ValueError):
                series_verify.frames(item)
        qa["frames"][39]["contact_mm"] = {"foot": 11}
        with self.assertRaises(ValueError):
            series_verify.frames(qa)

    def test_count_availability_separately_from_geometry_and_duplicates(self):
        result = series_verify.totals(
            [
                {
                    "key": k,
                    "playable": True,
                    "passed": p,
                    "errors": {} if p else {"geometry": "issue"},
                    "sha256": {k + "-720.mp4": "same"},
                }
                for k, p in (("one", True), ("two", False))
            ]
        )
        self.assertEqual(result["playable"], 2)
        self.assertEqual(result["passed"], 1)
        self.assertEqual(result["matching_videos"], [["one", "two"]])
