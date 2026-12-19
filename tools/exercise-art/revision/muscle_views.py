"""Optional second camera, using exactly the published recipe except for the viewing direction."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import REV, ART, read, write
from drive_check import require
from run import run
from inputs import stem
from release import checked


def camera_recipe(key, camera, recipes, queue):
    azimuth, elevation = camera["view"]
    require(0 <= azimuth < 360 and -50 <= elevation <= 85, key)
    return dict(recipes[key], view=[azimuth, elevation], family=queue[key]["family"], secondary=True)


def confirm(key, base, extra):
    require(base["exercise"] == extra["exercise"] == key and base["passed"] and extra["passed"], key)
    for field in ("weights", "materials", "poses", "params", "frame_sides", "frame_strength"):
        require(base[field] == extra[field], f"Changed motion in secondary view: {key}/{field}")
    require(len(base["frames"]) == len(extra["frames"]) == 90, key)
    for first, second in zip(base["frames"], extra["frames"], strict=True):
        require(first["frame"] == second["frame"] and abs(first["travel"] - second["travel"]) < 1e-6, key)
        for bone, angle in first["joints"].items():
            require(
                abs(angle - second["joints"][bone]) < 0.1, f"Unmatched pose {key}: {first['frame']} {bone}"
            )


def verify(recipes, queue, plans, strict, deep=False):
    primary = read(REV / "approved.json")
    entries = {}
    for key, info in plans.items():
        path = (REV / "passes" / info["tag"] / key).resolve()
        require(path.is_relative_to(REV / "passes") and path.name == key, key)
        receipt = path.with_suffix(".result.json")
        if not receipt.exists() or not read(receipt)["passed"]:
            require(not strict, "Pending angle: " + key)
            continue
        r = read(receipt)
        require(r["key"] == key and (ART / r["folder"]).resolve() == path, key)
        require(r["recipe"] == camera_recipe(key, info, recipes, queue), key)
        checked(path, key, r, deep)
        confirm(key, read(ART / primary[key] / "qa-report.json"), read(path / "qa-report.json"))
        entries[key] = r["folder"]
    return entries


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tag", help="Render only the entries assigned to this fresh tag")
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--recheck", action="store_true")
    args = p.parse_args()
    recipes, queue, plans = (
        read(REV / file) for file in ("recipes.json", "queue.json", "extra-angles.json")
    )
    if args.tag:
        group = [k for k, info in plans.items() if info["tag"] == args.tag]
        require(group, "No matching group")
        directory = (REV / "passes" / stem(args.tag)).resolve()
        require(
            directory.is_relative_to(REV / "passes") and directory.name == args.tag, "Invalid camera tag"
        )
        directory.mkdir(parents=True, exist_ok=True)
        opts = SimpleNamespace(mode="full", threads=1, tag=args.tag)

        def render(key):
            return run(opts, key, camera_recipe(key, plans[key], recipes, queue))

        with ThreadPoolExecutor(max_workers=args.jobs) as workers:
            complete = list(workers.map(render, group))
        require(all(complete), "A secondary angle failed")
    else:
        entries = verify(recipes, queue, plans, True, args.recheck)
        write(REV / "secondary.json", entries)
        print("Matched camera pairs:", len(entries))


if __name__ == "__main__":
    main()
