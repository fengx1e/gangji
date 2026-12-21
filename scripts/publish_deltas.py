"""After full downloads go live, build and independently verify patches for the last three bases."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.request import Request, build_opener

import apk_delta
import sync_release as sync


def bases(releases, version):
    candidates = {}
    for release in releases:
        tag = release["tag_name"]
        if (release["draft"] or release["prerelease"] or not re.fullmatch("v" + sync.VERSION, tag)):
            continue
        key = tuple(map(int, tag[1:].split(".")))
        if not (0, 6, 1) <= key < tuple(map(int, version.split("."))):
            continue
        phone = sync.packages(release)["phone"]
        if phone["version"] != tag[1:]:
            continue
        if key == (0, 6, 1) and not phone["name"].endswith("-b33.apk"):
            continue
        candidates[key] = phone
    return [candidates[k] for k in sorted(candidates, reverse=True)[:3]]


def upload(release_id, path):
    url = f"https://uploads.github.com/repos/{sync.REPO}/releases/{int(release_id)}/assets?name={path.name}"
    headers = {"Authorization": "Bearer " + os.environ["GH_TOKEN"],
               "Content-Type": "application/octet-stream", "Content-Length": str(path.stat().st_size)}
    with path.open("rb") as f:
        req = Request(url, f, headers, method="POST")
        with build_opener(sync.NoRedirect).open(req, timeout=300) as response:
            asset = json.load(response)
    if (asset["name"] != path.name or asset.get("digest") != "sha256:" + apk_delta.sha(path).hex()
            or asset["size"] != path.stat().st_size):
        raise ValueError("Patch upload verification failed")


def generate(directory, release, phone, pending):
    target = directory / phone["name"]
    sync.download(phone, "source", target)
    subprocess.run(["javac", "-d", str(directory),
                    "android/src/open/java/com/strengthvela/training/ApkDelta.java",
                    "scripts/VerifyDelta.java"], check=True)
    for old, name in pending:
        base, patch = directory / old["name"], directory / name
        sync.download(old, "source", base)
        apk_delta.build(base, target, patch)
        if patch.stat().st_size >= phone["size"]:
            continue
        result = directory / "result.apk"
        subprocess.run(["java", "-Xmx32m", "-cp", str(directory),
                        "com.strengthvela.training.VerifyDelta", base, target, patch, result], check=True)
        result.unlink()
        base.unlink()
        current = sync.api(sync.GH + "/releases/latest")
        if current["id"] != release["id"] or sync.packages(current)["phone"] != phone:
            raise RuntimeError("Release changed during verification")
        upload(release["id"], patch)


def run():
    latest = sync.api(sync.GH + "/releases/latest")
    phone = sync.packages(latest)["phone"]
    if tuple(map(int, phone["version"].split("."))) <= (0, 6, 1):
        print("First delta-capable build, no eligible sources yet")
        return
    if latest["tag_name"] != "v" + phone["version"]:
        raise ValueError("APK and tag must match")
    existing = sync.patches(latest, phone)
    pending = []
    for old in bases(sync.api(sync.GH + "/releases?per_page=30"), phone["version"]):
        name = phone["name"][:-4] + "-from-" + old["sha256"] + ".gjd"
        if name not in existing:
            pending.append((old, name))
    if pending:
        with tempfile.TemporaryDirectory() as root:
            generate(Path(root), latest, phone, pending)
    current = sync.api(sync.GH + "/releases/latest")
    if current["id"] != latest["id"] or sync.packages(current)["phone"] != phone:
        raise RuntimeError("Release changed before mirroring")
    files = sync.patches(current, phone)
    if files:
        sync.sync(current["tag_name"], files)


if __name__ == "__main__":
    run()
