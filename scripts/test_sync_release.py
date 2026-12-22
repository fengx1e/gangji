import base64
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import sync_release as s
import publish_deltas as deltas


def sample():
    def asset(name):
        return dict(name="LaiYingDe-" + name, size=36032, state="uploaded",
                    digest="sha256:" + "a" * 64)
    return dict(tag_name="v0.6.1", draft=False, prerelease=False, id=10,
                assets=[asset("Android-0.6.1.apk"), asset("Android-Watch-0.5.2.apk"),
                        asset("Vela-0.6.0.rpk"), asset("HarmonyOS-DevEco-0.6.1.zip")])


def template():
    html = '<p>0.6.0 migration</p>'
    for key in ["phone", "vela"]:
        html += (f'<a data-file="{key}" href="old"></a>' * 2
                 + f'<a data-fallback="{key}" href="old"></a>'
                 + f'<code data-sha256="{key}">old</code>')
        html += (f'<span data-version="{key}">old</span>'
                 f'<span data-size="{key}">old</span>') * (2 if key == "phone" else 1)
    return html


class ReleaseTest(unittest.TestCase):
    def test_build_suffix_rejected_after_061(self):
        release = sample()
        release["tag_name"] = "v0.6.2"
        release["assets"][0] = dict(release["assets"][0], name="LaiYingDe-Android-0.6.2-b34.apk")
        with self.assertRaisesRegex(ValueError, "without a build suffix"):
            s.packages(release)
        release["assets"][0] = dict(release["assets"][0], name="LaiYingDe-Android-0.6.2.apk")
        self.assertEqual("LaiYingDe-Android-0.6.2.apk", s.packages(release)["phone"]["name"])

    def test_build33_and_patch_mirrors(self):
        release = sample()
        old = release["assets"][0]
        newer = dict(old, name="LaiYingDe-Android-0.6.1-b33.apk", digest="sha256:" + "b" * 64)
        release["assets"].append(newer)
        files = s.packages(release)
        self.assertEqual("0.6.1", files["phone"]["version"])
        self.assertEqual(newer["name"], files["phone"]["name"])
        page = s.render(template(), files)
        self.assertEqual(3, page.count(newer["name"]))
        self.assertNotIn(old["name"], page)
        self.assertIn("b" * 64, page)
        name = newer["name"][:-4] + "-from-" + "a" * 64 + ".lyd"
        release["assets"].extend([dict(old, name=name, size=50), dict(old, name="../../escape.lyd")])
        self.assertEqual([name], list(s.patches(release, files["phone"])))
        self.assertNotIn(".lyd", s.render(template(), s.packages(release)))

    def test_eligible_sources(self):
        def version(v):
            r = sample()
            r["tag_name"] = "v" + v
            r["assets"][0]["name"] = f"LaiYingDe-Android-{v}.apk"
            return r
        releases = [version(f"0.6.{n}") for n in range(7)]
        self.assertEqual([], deltas.bases(releases, "0.6.2"))
        releases[1]["assets"].append(dict(releases[1]["assets"][0], name="LaiYingDe-Android-0.6.1-b33.apk"))
        self.assertEqual([], deltas.bases(releases, "0.6.2"))
        self.assertEqual(["0.6.2"], [p["version"] for p in deltas.bases(releases, "0.6.3")])
        releases[4]["prerelease"] = True
        self.assertEqual(["0.6.5","0.6.3","0.6.2"], [p["version"] for p in deltas.bases(releases,"0.6.6")])

    def test_mixed_versions_and_idempotence(self):
        files = s.packages(sample())
        result = s.render(template(), files)
        self.assertIn("0.6.0 migration", result)
        self.assertIn("v0.6.1/LaiYingDe-Vela-0.6.0.rpk", result)
        self.assertIn('data-version="vela">v0.6.0', result)
        self.assertEqual(3, result.count("35 KiB"))
        self.assertEqual(4, result.count(s.MIRROR))
        self.assertEqual(2, result.count(s.SOURCE))
        self.assertNotIn("Android-Watch", result)
        self.assertNotIn("old", result)
        self.assertEqual(result, s.render(result, files))
        with self.assertRaises(ValueError):
            s.render(result.replace('data-size="vela"', "missing"), files)

    def test_unsafe_or_partial_releases(self):
        for field, value in [("tag_name", "../bad"), ("draft", True), ("prerelease", True)]:
            with self.assertRaises(ValueError):
                s.packages(dict(sample(), **{field: value}))
        for assets in [sample()["assets"][:2], sample()["assets"] * 2]:
            with self.assertRaises(ValueError):
                s.packages(dict(sample(), assets=assets))
        r = sample()
        r["assets"][0]["digest"] = ""
        with self.assertRaises(ValueError):
            s.packages(r)

    @patch.object(s, "api")
    @patch.object(s, "download")
    def test_resume_partial_upload(self, download, api):
        files = s.packages(sample())
        phone = files["phone"]
        release = dict(tag_name="v0.6.1", id="23", assets=[phone])
        api.return_value = release
        with patch.object(s, "upload") as upload:
            s.sync("v0.6.1", files)
            upload.assert_called_once()
            self.assertEqual(upload.call_args.args[1], files["vela"])
            self.assertEqual(["mirror", "source", "mirror"],
                             [c.args[1] for c in download.call_args_list])
            release["assets"] = [dict(phone, size=12)]
            with self.assertRaises(ValueError):
                s.sync("v0.6.1", files)
            upload.assert_called_once()

    @patch.object(s, "api")
    @patch.object(s, "build_opener")
    def test_create_put_confirm(self, opener, api):
        missing = s.HTTPError(s.CNB, 404, "missing", {}, None)
        prefix = s.CNB + "/123"
        verify = prefix + "/asset-upload-confirmation/temporary/path"
        info = dict(upload_url="https://storage.example.org/upload", verify_url=verify)
        api.side_effect = [missing, dict(tag_name="v0.6.1", id=123), info, {}]
        files = s.packages(sample())
        release = s.cnb_release("v0.6.1", files)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "phone.apk"
            path.write_bytes(b"x" * files["phone"]["size"])
            s.upload(release, files["phone"], path)
        self.assertFalse(api.call_args_list[2].args[1]["overwrite"])
        put = opener.return_value.open.call_args.args[0]
        self.assertEqual("PUT", put.get_method())
        self.assertFalse(put.has_header("Authorization"))
        api.assert_called_with(verify, method="POST")

    @patch.object(s, "urlopen")
    def test_bad_digest(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.status = 200
        response.url = "https://asset.cnb.cool/example"
        response.headers.get_content_disposition.return_value = "attachment"
        response.read.side_effect = [b"x" * 36032, b""]
        with self.assertRaisesRegex(ValueError, "Integrity"):
            s.download(s.packages(sample())["vela"], "mirror")

    @patch.object(s.time, "sleep")
    @patch.object(s, "live_matches", return_value=True)
    @patch.object(s, "api")
    @patch.object(s, "sync")
    def test_publish_only_after_verification(self, sync, api, live, sleep):
        page = dict(content=base64.b64encode(template().encode()), sha="expected")
        api.side_effect = [sample(), page]
        sync.side_effect = ValueError("Corrupt file")
        with self.assertRaises(ValueError):
            s.run()
        self.assertEqual(api.call_count, 2)
        sync.side_effect = None
        api.side_effect = [sample(), page, dict(sample(), id=99)]
        with self.assertRaises(RuntimeError):
            s.run()
        self.assertEqual(api.call_count, 5)
        api.side_effect = [sample(), page, sample(), {}, {}, dict(status="built")]
        s.run()
        edit = api.call_args_list[-3].args[1]
        self.assertEqual(("gh-pages", "expected"), (edit["branch"], edit["sha"]))
        self.assertEqual(api.call_args_list[-2].args[0], s.GH + "/pages/builds")


if __name__ == "__main__":
    unittest.main()
