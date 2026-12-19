"""Re-open the encoded media and test physical load transfer independently."""
import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from batch import ART, DEST, exercise, folder, read, worklist
from series_verify import frames, material, media, require, screen
from load_path import transmission


def verify(row, tag):
    key = row["key"]
    dest = folder(row, tag)
    ex = exercise(row)
    qa = read(dest / "qa-report.json")
    old = read(ART / row["source"] / "qa-report.json")
    for field in ("exercise", "params", "name", "scene", "motion", "weights", "frame_sides", "poses"):
        require(qa[field] == old[field], "Source changed " + field)
    result = dict(key=key, name=ex.name, version=row["version"])
    frames(qa)
    result["drive"] = qa["frames"][0]["motion_sample"]["drive"]
    result["stroke_mm"] = transmission(qa["frames"], ex.params["limb_mode"])
    material(ex, qa, None)
    media(dest, key, result)
    screen(qa, result)
    result.pop("edge")
    result["primary_peak_px"] = max(result.pop("primary"))
    result["max_sync_mm"] = max(f["sync_mm"] for f in qa["frames"])
    result["offset_mm"] = qa["frames"][0]["motion_sample"]["offset_mm"]
    result["webp_bytes"] = (dest / f"{key}-360.webp").stat().st_size
    result.update(qa["summary"])
    result.pop("peak_rotation_step")
    result["new"] = dest.relative_to(ART).as_posix()
    result["old"] = Path(row["source"]).as_posix()
    return result


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--tag", default="integrated")
    cli.add_argument("--group", choices=("dual", "single", "all"), default="all")
    cli.add_argument("--ready", action="store_true")
    args = cli.parse_args()
    rows = worklist(args.group)
    passed, errors = [], {}
    for key, row in rows.items():
        if args.ready and not (folder(row, args.tag) / f"{key}-360.webp").is_file():
            continue
        try:
            passed.append(verify(row, args.tag))
            print("OK", key, flush=True)
        except Exception as exc:
            errors[key] = str(exc)
            print("FAIL", key, exc, flush=True)
    complete = len(passed) == len(rows) and not errors
    data = dict(complete=complete, expected=len(rows), checked=len(passed) + len(errors),
                passed=passed, failed=errors)
    name = "preflight.json" if args.ready else "verified.json"
    if args.group != "all":
        name = args.group + "-" + name
    (DEST / args.tag / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    if errors or not (args.ready or complete):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
