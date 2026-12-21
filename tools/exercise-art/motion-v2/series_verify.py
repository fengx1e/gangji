"""Audit an external motion ledger. File coverage and release readiness are distinct."""

import argparse
import collections
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from inputs import Handoff, read, stem
from PIL import Image, ImageChops
from series_build import save
from series_input import ROOT, digest, exercise, external
from verify_batch import (
    FRAMES,
    check_highlights,
    check_picture_margin,
    check_primary_pixels,
    command,
    require,
)

SUFFIXES = ("720.mp4", "720.webp", "360.webp", "start.png", "middle.png", "end.png")
ARM_SEGMENTS = frozenset(
    f"{part}.{side}"
    for side in ("L", "R")
    for part in (
        "clavicle",
        "upperarm01",
        "upperarm02",
        "lowerarm01",
        "lowerarm02",
        "wrist",
    )
)
PROBES = ("media", "source", "geometry", "materials", "visibility")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def catalog(data):
    """Read only the App's generated JSON value. No code from that file is run."""
    text = (ROOT / "android/src/main/assets/catalog.js").read_text(encoding="utf-8-sig")
    _, sep, value = text.partition("window.EXERCISE_LIST=")
    require(sep, "Missing catalog array")
    rows = json.JSONDecoder().raw_decode(value.lstrip())[0]
    require(all(re.fullmatch(r"lyd_[0-9]{4,}", r["k"]) for r in rows),
            "Expected registered built-in IDs in the App catalog")
    by_key = {stem(r["k"]): r for r in rows}
    require(
        len(rows) == len(by_key) and set(by_key) == set(data.master),
        "App and master keys differ",
    )
    drops = read(data.root / "build/work/class_overrides.json")["drop"]
    require(not set(drops).intersection(by_key), "Retired exercise found in catalog")
    for k, row in by_key.items():
        require(row["n"] == data.master[k]["name"], f"Catalog name differs for {k}")
    return by_key


def check_movie(path):
    raw = command(
        "ffprobe",
        "-v",
        "error",
        "-count_frames",
        "-show_streams",
        "-of",
        "json",
        str(path),
    )
    streams = json.loads(raw)["streams"]
    require(len(streams) == 1, "Unexpected stream count")
    info = streams[0]
    require(
        (
            info["width"],
            info["height"],
            info["codec_name"],
            info["avg_frame_rate"],
            int(info["nb_read_frames"]),
            float(info["duration"]),
        )
        == (720, 720, "h264", "30/1", 90, 3),
        "MP4 does not match the delivery profile",
    )


def webp(path, size, observations):
    with Image.open(path) as image:
        require(
            (image.format, image.size, image.n_frames, image.info.get("loop"))
            == ("WEBP", (size, size), 90, 0),
            f"Invalid animation {path.name}",
        )
        first = image.convert("RGB").tobytes()
        elapsed = 0
        distinct = set()
        counts = []
        edge = None
        for f in FRAMES:
            image.seek(f - 1)
            image.load()
            elapsed += image.info["duration"]
            rgb = image.convert("RGB")
            small = rgb.resize((80, 80), Image.Resampling.BOX)
            distinct.add(small.tobytes())
            if size == 360:
                green = rgb.getchannel("G")
                if edge is None:
                    try:
                        check_picture_margin(green, f)
                    except ValueError as exc:
                        edge = str(exc)
                counts.append(
                    sum(
                        ImageChops.subtract(rgb.getchannel("R"), green).histogram()[
                            107:
                        ]
                    )
                )
        require(elapsed == 3000 and first == rgb.tobytes(), f"Loop error {path.name}")
        require(len(distinct) > 1, f"No movement {path.name}")
        observations[str(size)] = {"distinct": len(distinct), "duration_ms": elapsed}
        if size == 360:
            observations.update(edge=edge, primary=counts)


def artifacts(folder, k):
    return [*(folder / f"{k}-{s}" for s in SUFFIXES), folder / "qa-report.json"]


def media(folder, k, result):
    files = artifacts(folder, k)
    for path in files:
        require(path.is_file() and path.stat().st_size > 0, f"Missing {path.name}")
    result["sha256"] = {p.name: sha(p) for p in files}
    result["bytes"] = sum(p.stat().st_size for p in files[:3])
    check_movie(files[0])
    webp(files[1], 720, result)
    webp(files[2], 360, result)
    for path in files[3:6]:
        with Image.open(path) as pic:
            require(
                pic.format == "PNG" and pic.size == (1024, 1024),
                f"Wrong still format {path.name}",
            )
            pic.verify()


def frames(qa):
    require(qa["mode"] in ("coverage", "full"), "Not the full frame set")
    require(
        qa["summary"]["frames"] == 90 and [x["frame"] for x in qa["frames"]] == FRAMES,
        "Incomplete evidence",
    )
    require(0 <= qa["summary"]["loop_matrix_delta"] <= 1e-6, "Skeletal seam")
    if "prop_loop_matrix_delta" in qa:
        require(0 <= qa["prop_loop_matrix_delta"] <= 2e-5, "Equipment seam")
    if "surface_loop_delta_m" in qa:
        require(0 <= qa["surface_loop_delta_m"] <= 2e-6, "Skin seam")
    require(
        qa["passed"] is True and qa["violations"] == [],
        "Geometry issues in qa-report.json",
    )
    for row in qa["frames"]:
        f = row["frame"]
        # Recheck the evidence instead of trusting a possibly stale pass bit.
        steps = row.get("rotation_step_deg")
        require(
            isinstance(steps, dict)
            and steps.keys() == (ARM_SEGMENTS if f > 1 else set())
            and all(type(x) in (float, int) and 0 <= x <= 22 for x in steps.values()),
            f"Missing or excessive arm rotation step at frame {f}",
        )
        for field, limit in (("contact_mm", 10), ("penetration_mm", 5)):
            values = row[field].values()
            require(
                values
                and all(type(v) in (float, int) and 0 <= v <= limit for v in values),
                f"{field} frame {f}",
            )
        require(
            0 <= row["drift_mm"] <= 1
            and (row.get("sync_mm") is None or 0 <= row["sync_mm"] <= 1)
            and row.get("face_mm", 30) >= 30,
            f"Drift or clearance at {f}",
        )


def check_source(k, qa, data, item, entry, ex):
    require(qa["exercise"] == k and qa["name"] == ex.name, "Catalog identity mismatch")
    if item is None:
        require(
            str(entry["batch"]).isdigit()
            and int(entry["batch"]) >= 1
            and data.master[k]["priority"] == "P1",
            "Invalid first-tier batch",
        )
        return
    require(qa["batch"] == item["batch"] == entry["batch"], "Wrong batch")
    require(
        qa["source"] == item["source"]
        and qa["plan_sha256"] == digest(item)
        and qa["design"] == item["design"],
        "Plan or source changed",
    )
    require(
        qa["motion"] == ex.motion and qa["scene"] == ex.scene, "Motion or scene changed"
    )
    for name, value in ex.params.items():
        require(
            value is not None and value != "?" and qa["params"].get(name) == value,
            f"Unresolved or changed {name}",
        )


def material(ex, qa, item):
    if item is None:
        check_highlights(ex, qa)
        return
    require(qa["weights"] == ex.weights, "Wrong muscle weights")
    design = item["design"]
    active = design.get("side", "L" if ex.unilateral else "both")
    alternating = ex.params["limb_mode"] == "alternating"
    require(active in ("L", "R", "both"), "Unknown side")
    if ex.unilateral and active == "both":
        require(
            design["rig"] == "walk" or alternating,
            "Bilateral mask for a unilateral movement",
        )
    sides = []
    amplitudes = []
    for row in qa["frames"]:
        u = row["travel"]
        sides.append(("L" if u >= 0 else "R") if alternating else active)
        v = min(1, abs(u) / 0.22) if alternating else 1
        amplitudes.append(v * v * (3 - 2 * v))
    require(
        len(sides) == 90
        and qa["frame_sides"] == sides
        and set(qa["materials"]) == set(sides),
        "Side timing error",
    )
    require(
        len(qa["frame_strength"]) == 90
        and all(
            abs(a - b) < 1e-5
            for a, b in zip(qa["frame_strength"], amplitudes, strict=True)
        ),
        "Highlight strength mismatch",
    )
    if alternating:
        require(
            set(sides) == {"L", "R"} and amplitudes[0] == amplitudes[-1] == 0,
            "Missing handover",
        )
        require(
            max(abs(v - amplitudes[i - 1]) for i, v in enumerate(amplitudes)) < 0.36,
            "Highlight handover discontinuity",
        )
    for side, masks in qa["materials"].items():
        target = {s: ex.weights if side in (s, "both") else {} for s in ("L", "R")}
        require(masks == target, f"Wrong muscle masks {side}")


def screen(qa, observations):
    require(not observations["edge"], observations["edge"])
    check_primary_pixels(observations["primary"], qa)


def audit(folder, k, data, item, entry):
    result = {"key": k, "batch": entry["batch"], "errors": {}}
    qa = read(folder / "qa-report.json")
    ex = exercise(data, k, item) if item is not None else data.exercise(k)
    for label, func, args in (
        ("media", media, (folder, k, result)),
        ("source", check_source, (k, qa, data, item, entry, ex)),
        ("geometry", frames, (qa,)),
        ("materials", material, (ex, qa, item)),
        ("visibility", screen, (qa, result)),
    ):
        try:
            func(*args)
        except (
            OSError,
            KeyError,
            TypeError,
            IndexError,
            ValueError,
            EOFError,
            subprocess.SubprocessError,
        ) as exc:
            result["errors"][label] = str(exc)
    result["playable"] = "media" not in result["errors"]
    result["passed"] = not result["errors"]
    counts = result.pop("primary", [])
    if counts:
        result["primary_peak"] = max(counts)
    result["violations"] = len(qa.get("violations", []))
    return result


def locate(preview, k, entry):
    path = external(preview / entry["media"])
    require(
        path.is_relative_to(preview)
        and path.name == f"{stem(k)}-720.mp4"
        and path.parent.name == k,
        "Incorrect media path",
    )
    return path.parent


def check_members(data, plan, ledger):
    require(set(ledger) == set(data.master), "Missing or extraneous ledger keys")
    expect = {k for k, r in data.master.items() if r["priority"] in ("P2", "P3")}
    require(set(plan) == expect, "Missing or extraneous plan entries")
    for k, item in plan.items():
        exercise(data, k, item)
        require(ledger[k]["batch"] == item["batch"], f"Batch mismatch {k}")


def totals(results):
    summary = {
        "total": len(results),
        "playable": sum(r["playable"] for r in results),
        "passed": sum(r["passed"] for r in results),
    }
    summary["issues"] = dict(
        collections.Counter(t for r in results for t in r["errors"])
    )
    matches = collections.defaultdict(list)
    for row in results:
        k = row["key"]
        file_hash = row.get("sha256", {}).get(k + "-720.mp4")
        if file_hash:
            matches[file_hash].append(k)
    summary["matching_videos"] = [ks for ks in matches.values() if len(ks) > 1]
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "plan", "ledger", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("targets", nargs="*")
    args = parser.parse_args()
    ledger = read(external(args.ledger))
    preview = external(args.ledger).parent
    out = external(args.out)
    data = Handoff(external(args.data))
    catalog(data)
    plan = read(external(args.plan))["motions"]
    check_members(data, plan, ledger)
    wanted = set(args.targets)
    unknown = wanted - set(ledger) - {r["batch"] for r in ledger.values()}
    if unknown:
        parser.error(f"Unknown targets {unknown}")
    out.mkdir(parents=True, exist_ok=True)
    results = []
    for k, entry in ledger.items():
        if wanted and k not in wanted and entry["batch"] not in wanted:
            continue
        try:
            folder = locate(preview, k, entry)
            value = audit(folder, k, data, plan.get(k), entry)
        except (OSError, ValueError, KeyError) as exc:
            value = {
                "key": k,
                "batch": entry["batch"],
                "errors": {"media": str(exc)},
                "playable": False,
                "passed": False,
            }
        results.append(value)
    summary = totals(results)
    print(json.dumps(summary, ensure_ascii=False))
    save(out / "series-report.json", {"summary": summary, "results": results})
    if not results or summary["passed"] != len(results) or summary["matching_videos"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
