"""Regression paths for partial renders and the non-delivery proof mode."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import build
from verify_batch import check_media


class ProofTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)
        self.args = SimpleNamespace(
            data=self.out,
            body=self.out,
            out=self.out,
            blender="blender",
            proof_only=True,
            check_only=False,
            loading="plate_loaded",
            camera_plan=self.out / "plan.json",
        )
        self.exercise = SimpleNamespace(
            asset_group="lever_station", params={}, motion="test"
        )
        self.data = SimpleNamespace(exercise=lambda key: self.exercise)
        self.report = {"mode": "proof", "exercise": "sample", "passed": True}

    def test_proof_uses_same_inputs_and_skips_media_encoder(self):
        def execute(command, check):
            self.assertTrue(check)
            self.assertIn("--proof-only", command)
            self.assertEqual(command[command.index("-t") + 1], "1")
            self.assertNotIn("--check-only", command)
            self.assertEqual(
                command[command.index("--camera-plan") + 1],
                str(self.args.camera_plan.resolve()),
            )
            self.assertEqual(command[command.index("--loading") + 1], self.args.loading)
            folder = self.out / "sample"
            folder.mkdir()
            (folder / "qa-report.json").write_text(
                json.dumps(self.report), encoding="utf-8"
            )

        with (
            patch.object(build.subprocess, "run", execute),
            patch.object(build, "encode") as encode,
        ):
            self.assertEqual(build.run("sample", self.args, self.data), self.report)
            encode.assert_not_called()

    def test_proof_is_not_deliverable(self):
        with self.assertRaisesRegex(ValueError, "Incomplete full QA"):
            check_media(self.out, "sample", self.report)

    def test_batch_cannot_overwrite_existing_delivery(self):
        existing = self.out / "existing.txt"
        existing.write_text("preserve", encoding="utf-8")
        args = ["build.py", "--batch", "1", "--proof-only"]
        for flag in ("--data", "--body", "--out"):
            args.extend([flag, str(self.out)])
        stderr = io.StringIO()
        with (
            patch.object(sys, "argv", args),
            contextlib.redirect_stderr(stderr),
            self.assertRaises(SystemExit),
        ):
            build.main()
        self.assertIn("fresh output folder", stderr.getvalue())
        self.assertEqual(existing.read_text(encoding="utf-8"), "preserve")
