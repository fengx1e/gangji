"""Validate and publish personal additions. Never edit the main render tree."""
import argparse
import json
import shutil
from datetime import datetime
from html import escape
from pathlib import Path
from zipfile import ZipFile

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_personal import ART, TEMPLATES, new_exercise
from series_verify import artifacts, frames, material, media, read, require, screen, sha

ROOT = ART / "personal-six"


def check_otis_press(records):
    """Prevent the earlier extended-arm sit-up from passing as a chest-to-overhead press."""
    bottom = [r for r in records if r["travel"] == 0]
    top = [r for r in records if r["travel"] == 1]
    require(bottom and top, "Missing Otis endpoints")
    for r in bottom:
        require(r["contact_mm"].get("plate / chest", float("inf")) <= 10,
                f"Plate must return to the chest on frame {r['frame']}")
    for side in ("L", "R"):
        joint = "elbow_" + side
        require(min(r["joints"][joint] for r in bottom) > 90, "Elbows not bent at start")
        require(max(r["joints"][joint] for r in top) < 25, "Incomplete overhead press")
        for a, b in zip(records, records[1:]):
            direction = b["travel"] - a["travel"]
            change = b["joints"][joint] - a["joints"][joint]
            require(direction * change <= 0 or abs(change) < 0.5,
                    f"Press out of sync on frame {b['frame']}")


def check_support(key, records):
    if key == "floor-seated-underhand-single-arm-pulldown":
        required = {"foot.L", "foot.R", "ground / trunk", "grip_center.R", "grip_surface.R", "grip_center.L"}
        for r in records:
            require(required <= r["contact_mm"].keys(), "Missing seated or grip contact")
            sample = r["motion_sample"]
            require(sample["post_height_m"] > .45 and sample["post_forward_m"] > .35
                    and sample["post_wrist_deg"] < 10 and "ground / hand.R" not in r["contact_mm"],
                    f"Missing forward post support on frame {r['frame']}")
            require(sample["post_index_below_pinky_mm"] > 40
                    and sample["post_thumb_below_center_mm"] > 10,
                    f"Expected thumb-down grip on the fixed post on frame {r['frame']}")
            require(sample["pull_palm_medial"] > .95
                    and abs(sample["pull_palm_fore_aft"]) < .15
                    and sample["pull_index_behind_pinky_mm"] > 40,
                    f"Expected neutral grip on the moving handle on frame {r['frame']}")
            for side in ("L", "R"):
                require(70 < r["joints"]["knee_" + side] < 105
                        and 20 < r["joints"]["hip_abd_" + side] < 40,
                        f"Expected bent, separated legs on frame {r['frame']}")
            require(sample["wrist_offset_deg"] < 5 and sample["cable_vertical_deg"] < 13,
                    f"Check wrist or cable angle on frame {r['frame']}")
            require(all(r["contact_mm"][f"finger{i} / {target}"] < 2
                        for i in range(1,6) for target in ("grip", "post")),
                    f"Finger off handle on frame {r['frame']}")
            require(set(r["lines_mm"]) == {"L"} and r["sync_mm"] is not None,
                    "Expected one driven cable")
            require(r["cable_skin_hits"] == {}, "Cable intersects the body")
        angles = [r["joints"]["elbow_L"] for r in records]
        require(min(angles) < 35 and max(angles) > 100, "Incomplete pull")
    elif key == "machine-face-pulls":
        for r in records:
            require({"grip_center.L", "grip_center.R"} <= r["contact_mm"].keys()
                    and set(r["lines_mm"]) == {"L","rope"} and not r["cable_skin_hits"],
                    "Expected a shared rope without body crossings")
    elif key in ("decline-otis-up", "decline-russian-twist", "decline-crunch"):
        required = {"chest_pad"} | {part+"."+side for part in ("instep","knee","shin","grip_center") for side in ("L","R")}
        require(all(required <= r["contact_mm"].keys() for r in records),
                "Missing decline bench or plate contact")
        if key == "decline-russian-twist":
            travel = [r["travel"] for r in records]
            require(min(travel) < -.99 and max(travel) > .99, "Missing rotation to one side")


def audit(key, folder):
    qa = read(folder / "qa-report.json")
    ex = new_exercise(key)
    for field, expected in [
        ("exercise", key), ("name", ex.name), ("motion", ex.motion),
        ("params", ex.params), ("weights", ex.weights),
    ]:
        require(qa[field] == expected, f"{key}: stale {field}")
    result = {"key": key, "name": ex.name, "template": TEMPLATES[key]}
    frames(qa)
    check_support(key, qa['frames'])
    if key in ('ex_0641', 'decline-otis-up'):
        check_otis_press(qa['frames'])
    material(ex, qa, None)
    media(folder, key, result)
    screen(qa, result)
    result.pop("primary")
    result.pop("edge")
    summary = qa["summary"]
    result.update(
        passed=True, playable=True, frames=summary["frames"],
        max_penetration_mm=summary["max_penetration_mm"],
        max_contact_mm=summary["max_contact_mm"],
        loop_matrix_delta=summary["loop_matrix_delta"],
        webp_bytes=(folder / f"{key}-360.webp").stat().st_size,
    )
    print(key, ex.name, result["webp_bytes"], "OK", flush=True)
    return result


def preview(rows):
    cards = []
    for row in rows:
        key = row["key"]
        base = f"outputs/{key}/{key}"
        cards.append(f"""
        <article>
          <video muted autoplay loop playsinline controls poster="{base}-360.webp"
                 aria-label="{escape(row['name'])}" src="{base}-720.mp4"></video>
          <h2>{escape(row['name'])}</h2>
          <nav><a href="{base}-360.webp">360 动图</a>
            <a href="{base}-720.webp">720 动图</a>
            <a href="{base}-720.mp4">MP4</a>
            <a href="outputs/{key}/qa-report.json">检查</a></nav>
        </article>""")
    layout = Path(__file__).with_name("preview.html").read_text(encoding="utf-8")
    return layout.replace("<!--count-->", str(len(rows))).replace("<!--cards-->", "".join(cards))


def deliver(tags):
    sources = {k: ROOT / tags.get(k, "render") / k for k in TEMPLATES}
    rows = [audit(k, folder) for k, folder in sources.items()]
    hashes = {r["sha256"][r["key"] + "-360.webp"] for r in rows}
    require(len(hashes) == len(rows), "Repeated animation")
    with ZipFile(ROOT / "personal-webp.zip", "w") as package:
        for r in rows:
            k = r["key"]
            dest = ROOT / "outputs" / k
            dest.mkdir(exist_ok=True, parents=True)
            for source in artifacts(sources[k], k):
                copy = dest / source.name
                if not copy.is_file() or sha(copy) != r['sha256'][source.name]:
                    shutil.copyfile(source, copy)
                require(sha(copy) == r["sha256"][source.name], f"Copy mismatch: {copy}")
            package.write(dest / f"{k}-360.webp", f"motions/{k}.webp")
    data = {"built": datetime.now().astimezone().isoformat(), "results": rows}
    (ROOT / "index.html").write_text(preview(rows), encoding="utf-8")
    tmp = ROOT / "manifest.tmp"
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(ROOT / "manifest.json")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("selections", nargs="*", metavar="KEY=TAG")
    tags = {}
    for selection in cli.parse_args().selections:
        key, _, tag = selection.partition("=")
        if key not in TEMPLATES or not tag.replace("-", "").isalnum() or tag.lower() == "outputs":
            cli.error("Expected a known key and single render folder")
        tags[key] = tag
    deliver(tags)
