"""Synthetic media and acceptance records. Does not need the app, Blender or a user archive."""

import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from review_board import atlas, focus, make_page, tile
from review_series import scan
from review_snapshot import approved, audit_geometry, check_media, delivery, digest, inside, keyed, store


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def test_keep_approval_only_for_the_same_name_and_file(self):
        original = dict(name="平板卧推", sha256="a", approved=True)
        self.assertTrue(approved(original, "平板卧推", "a"))
        self.assertFalse(approved(original, "上斜卧推", "a"))
        self.assertFalse(approved(original, "平板卧推", "b"))
        self.assertFalse(approved({**original, "approved": False}, "平板卧推", "a"))

    def test_paths_and_duplicate_keys(self):
        with self.assertRaises(ValueError):
            inside(self.root, "../outside.webp")
        with self.assertRaises(ValueError):
            keyed([{"key": "lyd_0256"}, {"key": "lyd_0256"}])
        with self.assertRaises(ValueError):
            keyed([{"key": "bad/name"}])

    def test_geometry_uses_individual_frames(self):
        data = dict(
            exercise="demo",
            mode="full",
            passed=True,
            violations=[],
            summary=dict(
                frames=90,
                evaluated_skin_frames=90,
                max_contact_mm=1.0,
                max_penetration_mm=1.2,
                max_drift_mm=0.02,
                loop_matrix_delta=0.0,
            ),
            frames=[
                dict(
                    frame=n,
                    contact_mm={"hand": 1.0},
                    penetration_mm={"bar": 1.2},
                    drift_mm=0.02,
                    sync_mm=0.01,
                )
                for n in range(1, 91)
            ],
        )
        path = self.root / "qa-report.json"

        def validate():
            store(path, data)
            return audit_geometry(path, "demo", full=True)

        self.assertEqual(validate()["frames"], 90)
        for field, bad in (
            ("frame", 2),
            ("contact_mm", {}),
            ("contact_mm", {"hand": 10.01}),
            ("penetration_mm", {"plate": 5.01}),
            ("contact_mm", {"hand": 3.5}),
            ("sync_mm", 1.0),
            ("drift_mm", 1.01),
            ("face_mm", 29.99),
        ):
            old = data["frames"][27]
            data["frames"][27] = {**old, field: bad}
            with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                validate()
            data["frames"][27] = old
        data["summary"]["evaluated_skin_frames"] = 89
        with self.assertRaises(ValueError):
            validate()

    def test_reject_a_mixed_attempt_even_if_webp_is_unchanged(self):
        folder = self.root / "passes/study1/demo"
        folder.mkdir(parents=True)
        record = folder.with_name("demo.result.json")
        artifacts = [
            "demo-" + n for n in ("start.png", "middle.png", "end.png", "720.webp", "720.mp4", "360.webp")
        ]
        artifacts.append("qa-report.json")
        for f in artifacts:
            (folder / f).write_text(f, encoding="utf8")
        store(
            record,
            dict(
                key="demo",
                folder="passes/study1/demo",
                mode="full",
                passed=True,
                violations={},
                sha256={f: digest(folder / f) for f in artifacts},
            ),
        )
        self.assertEqual(delivery(self.root, record, "demo")["webp"], "passes/study1/demo/demo-360.webp")
        (folder / "demo-middle.png").write_text("other attempt", encoding="utf8")
        with self.assertRaises(ValueError):
            delivery(self.root, record, "demo")

    def test_decode_scan_and_frame_sheet_are_in_lockstep(self):
        path = self.root / "assets/motions/demo.webp"
        path.parent.mkdir(parents=True)
        images = [Image.new("RGB", (360, 360), (180 + i % 54, 30, 18)) for i in range(89)]
        images.append(images[0])

        def encode(duration):
            images[0].save(
                path,
                format="WEBP",
                save_all=True,
                append_images=images[1:],
                loop=0,
                duration=duration,
                lossless=True,
                method=0,
            )
            return dict(
                key="demo", path="assets/motions/demo.webp", sha256=digest(path), bytes=path.stat().st_size
            )

        row = encode([33, 33, 34] * 30)
        self.assertEqual(check_media(self.root, row), {"duration_ms": 3000, "seam_mae": 0.0})
        metrics = scan(path)
        self.assertGreater(metrics["maxStep"], 0.0)
        self.assertEqual(metrics["cut"], 0.0)
        self.assertEqual(metrics["visible"], 90)
        sha, h = atlas(self.root, (row["sha256"], path), {})
        self.assertEqual(digest(self.root / (sha + ".webp")), h)
        with Image.open(self.root / (sha + ".webp")) as sprite:
            for n in (0, 9, 10, 50, 89):
                self.assertEqual(sprite.getpixel(tile(n)), images[n].getpixel((0, 0)))
        with self.assertRaises(ValueError):
            check_media(self.root, encode([33] * 90))
        with self.assertRaises(ValueError):
            atlas(self.root, (sha, path), {sha: h})

    def test_notes_remain_plain_data_and_keyframes_follow_keys(self):
        store(self.root / "current-media.json", {})
        rows = [{"key": "lyd_0028", "order": 222, "text": "</script><b>意外的标记</b>"}]
        self.assertEqual(focus(rows[0], {"lyd_0028": 51}), 51)
        with self.assertRaises(ValueError):
            focus(rows[0], {"lyd_0028": 0})
        make_page(self.root, rows)
        page = (self.root / "总览.html").read_text(encoding="utf8")
        self.assertNotIn(rows[0]["text"], page)
        payload = json.loads(page.split('id="payload">', 1)[1].split("</script>", 1)[0])
        self.assertEqual(payload["rows"], rows)
