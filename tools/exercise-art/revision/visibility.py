"""Compare only the two local Blender renders of a key, never external comparison media."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from statistics import median
from PIL import Image, ImageChops
from evidence import ART, REV, read, write


def measure(key, folder):
    media = (ART / folder / (key + "-360.webp")).resolve()
    if not media.is_relative_to(ART) or media.parent.name != key:
        raise ValueError(media)
    if not (media.parent / "qa-report.json").is_file():
        raise ValueError("No production report for " + key)
    if not any(
        media.is_relative_to(ART / root)
        for root in (
            "stage-1-polish",
            "stage-2",
            "stage-3",
            "stage-5",
            "stage-6",
            "p1-visibility",
            "p1-contact-checks",
            "motion-coverage/outputs",
            "personal-six/outputs",
            "revision-2/passes",
            REV / "passes",
        )
    ):
        raise ValueError("Not a Blender output " + str(media))
    counts, sizes = [], []
    with Image.open(media) as im:
        if im.size != (360, 360):
            raise ValueError(media)
        for idx in range(im.n_frames):
            im.seek(idx)
            r, g, b = im.convert("RGB").split()
            # Require red dominance over both channels. Amber equipment accents are excluded.
            h = ImageChops.subtract(r, ImageChops.lighter(g, b)).histogram()
            counts.append(sum(h[77:]))
            sizes.append(sum(g.histogram()[:221]))
    return {
        "peak": max(counts),
        "median": round(median(counts)),
        "visible_median": round(median(sizes)),
        "frames": len(counts),
    }


def main():
    scope = read(REV / "scope.json")
    active = read(REV / "approved.json")
    out = REV / "visibility.json"
    old = read(out) if out.exists() else {}
    results = {}
    for key, d in scope.items():
        if key not in active:
            continue
        folder = active[key]
        if key in old and old[key]["path"] == folder:
            results[key] = old[key]
            continue
        a = old[key]["before"] if key in old else measure(key, d["old"])
        b = measure(key, folder)
        results[key] = dict(
            number=d["number"],
            name=d["name"],
            path=folder,
            before=a,
            after=b,
            peak_ratio=round(b["peak"] / max(a["peak"], 1), 3),
            area_ratio=round(b["visible_median"] / max(a["visible_median"], 1), 3),
        )
        if len(results) % 30 == 0:
            write(out, {**old, **results})
    write(out, results)
    print("Own renders:", len(results))
    for key, v in results.items():
        if v["peak_ratio"] < 0.48 or v["area_ratio"] < 0.52 or v["after"]["peak"] < 90:
            print(v["number"], v["name"], v["before"]["peak"], v["after"]["peak"], v["area_ratio"])


if __name__ == "__main__":
    main()
