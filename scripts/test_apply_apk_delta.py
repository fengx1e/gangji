import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apk_delta
import apply_apk_delta


def _make_fake_apk(path, entries, trailing_sig=b""):
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as z:
        for name, data in entries:
            z.writestr(name, data)
    if trailing_sig:
        with path.open("ab") as f:
            f.write(trailing_sig)


class ApplyApkDeltaTest(unittest.TestCase):
    def test_round_trip_exact_bytes_and_trailing_signature(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shared_motion = bytes(range(256)) * 1200  # ~307 KB shared payload
            base = root / "LaiYingDe-Android-0.6.1.apk"
            target = root / "LaiYingDe-Android-0.6.3.apk"
            _make_fake_apk(
                base,
                [
                    ("assets/motions/lyd_0001.webp", shared_motion),
                    ("classes.dex", b"old-dex-" * 200),
                ],
                trailing_sig=b"OLD_SIG_BLOCK",
            )
            _make_fake_apk(
                target,
                [
                    ("assets/motions/lyd_0001.webp", shared_motion),
                    ("classes.dex", b"new-dex-v2-" * 250),
                ],
                trailing_sig=b"NEW_APK_SIGNING_BLOCK_V2_V3",
            )
            patch = root / "delta.lyd"
            apk_delta.build(base, target, patch)
            # Patch should be dramatically smaller than target because shared_motion is copied
            self.assertLess(patch.stat().st_size, 10000)

            rebuilt = root / "rebuilt.apk"
            target_bytes = target.read_bytes()
            expected_sha = hashlib.sha256(target_bytes).hexdigest()
            size, digest = apply_apk_delta.apply_delta(
                base, patch, rebuilt, expected_sha256=expected_sha, expected_size=len(target_bytes)
            )
            self.assertEqual(size, len(target_bytes))
            self.assertEqual(digest, expected_sha)
            self.assertEqual(rebuilt.read_bytes(), target_bytes)

    def test_rejects_wrong_base_and_expected_sha(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "base.apk"
            other = root / "other.apk"
            target = root / "target.apk"
            _make_fake_apk(base, [("a.bin", b"A" * 1024)])
            _make_fake_apk(other, [("a.bin", b"B" * 1024)])
            _make_fake_apk(target, [("a.bin", b"A" * 1024), ("b.bin", b"C" * 512)])
            patch = root / "delta.lyd"
            apk_delta.build(base, target, patch)

            with self.assertRaisesRegex(ValueError, "Base SHA-256 mismatch"):
                apply_apk_delta.apply_delta(other, patch, root / "out1.apk")
            self.assertFalse((root / "out1.apk").exists())

            with self.assertRaisesRegex(ValueError, "Header target SHA-256 mismatch"):
                apply_apk_delta.apply_delta(base, patch, root / "out2.apk", expected_sha256="0" * 64)
            self.assertFalse((root / "out2.apk").exists())

            with self.assertRaisesRegex(ValueError, "Header target size mismatch"):
                apply_apk_delta.apply_delta(base, patch, root / "out3.apk", expected_size=123)
            self.assertFalse((root / "out3.apk").exists())


if __name__ == "__main__":
    unittest.main()
