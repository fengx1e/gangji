"""Secondary checks on the actual 360 px release streams, including transitions.

Run after review_snapshot.py selection and before packaging. Only opens the two
in-house, QA-linked Blender renders for each ledger entry.
"""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median

from PIL import Image, ImageChops, ImageStat

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_snapshot import digest, inside, keyed, load, require, store


def average(frame):
    means = ImageStat.Stat(frame).mean
    return round(sum(means) / len(means), 5)


def scan(path):
    amps, steps = [], []
    duration = 0
    first = prev = None
    with Image.open(path) as im:
        require(
            im.size == (360, 360) and im.n_frames == 90 and im.info.get("loop") == 0,
            "Wrong loop or resolution " + str(path),
        )
        for i in range(90):
            im.seek(i)
            rgb = im.convert("RGB")
            duration += im.info["duration"]
            r, g, b = rgb.split()
            histogram = ImageChops.subtract(r, ImageChops.lighter(g, b)).histogram()
            amps.append(sum(histogram[77:]))
            if i:
                steps.append(average(ImageChops.difference(prev, rgb)))
            else:
                first = rgb
            prev = rgb
        steps.append(average(ImageChops.difference(prev, first)))
    require(duration == 3000, "Wrong duration " + str(path))
    return {
        "red": amps,
        "motion": steps,
        "peak": max(amps),
        "median": median(amps),
        "still": sum(m < 0.07 for m in steps),
        "cut": steps[-1],
        "maxStep": max(steps),
        "maxFrame": steps.index(max(steps)) + 1,
        "lowest": min(amps),
        "visible": sum(x >= 16 for x in amps),
    }


def audit(rev, workers):
    art = rev.parent
    old = inside(art, load(rev / "coordination.json")["base"])
    originals = keyed(load(old / "manifest.json")["files"])
    ledger = keyed(load(rev / "review-all.json"))
    receipts = load(rev / "receipts.json")
    sources = load(rev / "old-sources.json")

    def compare(k):
        original = originals[k]
        old_clip = inside(old, original["path"])
        current = inside(art, ledger[k]["source"])
        before = inside(art, sources[k])
        require(
            before.name == current.name == k + "-360.webp"
            and before.parent.name == current.parent.name == k,
            "Unexpected key",
        )
        for p in (before, current):
            require((p.parent / "qa-report.json").is_file(), "Unknown source " + str(p))
        require(original["sha256"] == digest(old_clip) == digest(before), "Stale baseline " + k)
        a = scan(old_clip)
        if k in receipts:
            require(digest(current) == receipts[k]["sha256"], "Wrong selected render " + k)
            b = scan(current)
            require(b["cut"] <= max(0.55, b["maxStep"] * 0.25), "Visible loop cut " + k)
        else:
            require(digest(current) == original["sha256"], "Unreceipted change " + k)
            b = a
        return k, {"from": a, "to": b, "hash": digest(current)}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        records = dict(pool.map(compare, ledger))
    store(rev / "encoded-checks.json", records)
    print("Reviewed", len(records), "clips, including", len(receipts), "replacements")
    print("Largest seam on replacements", max((records[k]["to"]["cut"], k) for k in receipts))
    for k in receipts:
        old, new = (records[k][phase] for phase in ("from", "to"))
        if new["peak"] < 40 or new["visible"] < 45 or new["median"] < old["median"] * 0.5:
            print("Inspect lighting/view", k, new["visible"], new["peak"], old["median"], new["median"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("revision", type=Path)
    cli.add_argument("--jobs", type=int, default=4)
    args = cli.parse_args()
    audit(args.revision.resolve(), args.jobs)
