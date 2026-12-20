"""Decode every frame of the assembled offline WebPs. Requires Pillow with WebP support."""
import argparse
import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def decode(item):
    path, expected = item
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != expected:
        raise ValueError(f"Digest mismatch {path}")
    with Image.open(io.BytesIO(content), formats=["WEBP"]) as im:
        if im.size != (360, 360) or not im.is_animated or im.n_frames != 90 or im.info.get("loop") != 0:
            raise ValueError(f"Wrong canvas, duration or repeat {path}")
        total = 0
        pictures = set()
        for i in range(im.n_frames):
            im.seek(i)
            im.load()
            if im.info["timestamp"] != total:
                raise ValueError(f"Timing mismatch {path}, frame {i+1}")
            total += im.info["duration"]
            pictures.add(hashlib.sha256(im.tobytes()).digest())
        if total != 3000 or len(pictures) < 2:
            raise ValueError(f"Missing motion {path}")
    return {"sha256": expected, "frames": 90, "duration_ms": total, "distinct": len(pictures)}


def check(root, jobs):
    manifest = read(root / "manifest.json")
    filelist = {row["path"]: row["sha256"] for row in manifest["files"]}
    folder = root / "assets/motions"
    for key, item in read(folder / "variants.json")["items"].items():
        filelist["assets/motions/" + item["alternative"] + "/" + key + ".webp"] = item["sha256"]
    actual = {f.relative_to(root).as_posix() for f in folder.rglob("*.webp")}
    if len(filelist) != manifest["total"] + manifest["alternatives"] or set(filelist) != actual:
        raise ValueError("Extra, missing or duplicate clips")
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        tasks = ((root / rel, sha) for rel, sha in filelist.items())
        results = {}
        for relative, item in zip(filelist, pool.map(decode, tasks)):
            results[relative] = item
            if len(results) % 100 == 0:
                print(len(results), "/", len(filelist), flush=True)
    (root / "decoding.json").write_text(json.dumps(results, indent=2), encoding="utf8")
    print(len(results), "decoded files,", sum(r["frames"] for r in results.values()), "decoded frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--jobs", default=2, type=int)
    args = parser.parse_args()
    check(args.snapshot.resolve(), args.jobs)
