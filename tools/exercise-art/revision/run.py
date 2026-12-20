"""Stage releases by attempt. Reject geometry failures before video production."""
import argparse
import os
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import ART, COVER, DATA, HERE, REV, base_exercise, display_mask, read, write
from build import encode
from inputs import Handoff, stem
from series_input import exercise
from series_verify import frames, material, media, require, screen


def problems(qa):
    hits = {}
    for r in qa.get("violations", []):
        label = r.get("pair", r["test"])
        if label not in hits or r["value"] > hits[label][0]:
            hits[label] = [round(r["value"], 8), r["frame"]]
    return hits


def audit(key, folder, recipe):
    handoff = Handoff(DATA)
    if recipe["family"] != "v2":
        item = read(COVER / "plan.json")["motions"][key]
        ex = exercise(handoff, key, item)
        ex = display_mask(ex, item["design"], recipe)
        if "side" in recipe:
            item["design"]["side"] = recipe["side"]
    else:
        ex = base_exercise(handoff, key)
        item = None
    ex.params.update(recipe.get("params", {}))
    ex.weights = recipe.get("weights", ex.weights)
    qa = read(folder / "qa-report.json")
    require(qa["exercise"] == key and ex.name == qa["name"] and ex.weights == qa["weights"], "Wrong source")
    require(all(qa["params"].get(k) == v for k, v in ex.params.items()), "Unexpected change to parameters")
    frames(qa)
    if recipe.get("contralateral"):
        require(key == "kettlebell-suitcase-carry" and recipe["contralateral"] == "obliques"
                and ex.params["grasp"] in ("L","R"), "Unexpected asymmetric prescription")
        side = ex.params["grasp"]
        opposite = "R" if side == "L" else "L"
        expected = {side:{k:v for k,v in ex.weights.items() if k!="obliques"},
                    opposite:{"obliques":ex.weights["obliques"]}}
        require(qa["materials"] == {side:expected}, "Check the loaded arm and opposite obliques")
        require(qa["frame_sides"] == [side]*90 and qa["frame_strength"] == [1.0]*90,
                "Suitcase side timing error")
    else:
        material(ex, qa, item)
    result = {"key": key, "name": ex.name, "recipe": recipe, "folder": folder.relative_to(ART).as_posix()}
    from drive_check import check
    result["mechanism"] = check(qa, recipe)
    if "mix" in recipe:
        from highlight_mix import verify

        result["max_gain_step"] = verify(qa, recipe["mix"])
    media(folder, key, result)
    screen(qa, result)
    result["peak"] = max(result.pop("primary"))
    result.pop("edge")
    result["contact_mm"] = qa["summary"]["max_contact_mm"]
    result["penetration_mm"] = qa["summary"]["max_penetration_mm"]
    return result


def run(args, key, recipe):
    t = time.monotonic()
    base = (REV / "passes" / stem(args.tag)).resolve()
    path = base / stem(key)
    if not path.is_relative_to(REV):
        raise ValueError("Output outside preview")
    recipe_file = base / (key + ".recipe.json")
    log = base / (key + ".log")
    receipt = base / (key + ".result.json")
    status = dict(key=key, tag=args.tag, mode=args.mode, passed=False)
    try:
        if receipt.exists() or path.exists() or recipe_file.exists():
            raise FileExistsError(f"New tag required for {key}")
        write(recipe_file, recipe)
        print("Start", key, flush=True)
        # Keep evaluation of linked arm constraints deterministic. Use separate
        # Blender processes for throughput instead of sharing a dependency graph.
        threads = 1 if recipe.get("serial_pose") else args.threads
        status["threads"] = threads
        cmd = [os.environ["BLENDER"], "-b", "-t", str(threads), "--factory-startup",
               "--python-exit-code", "1", "--python", str(HERE / "render_revision.py"),
               "--", "--key", key, "--mode", args.mode, "--out", str(base)]
        with log.open("w", encoding="utf8") as f:
            code = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode
        if (path / "qa-report.json").is_file():
            qa = read(path / "qa-report.json")
            status["violations"] = problems(qa)
        if code:
            raise RuntimeError(f"Blender returned {code}")
        if args.mode == "full":
            encode(path, key)
            status.update(audit(key, path, recipe))
            status["passed"] = True
        else:
            status["geometry"] = qa.get("passed")
    except FileExistsError:
        raise
    except Exception as exc:
        status["error"] = str(exc)
        with log.open("a", encoding="utf8") as f:
            traceback.print_exc(file=f)
    status["seconds"] = round(time.monotonic() - t, 1)
    write(receipt, status)
    verdict = status.get("error") or ("QA failed" if status.get("violations") else "OK")
    print(key, status["seconds"], verdict, str(status.get("violations", {}))[:210], flush=True)
    return not status.get("error") and not status.get("violations")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("tag")
    p.add_argument("mode", choices=("check", "study", "full"))
    p.add_argument("keys", nargs="+")
    p.add_argument("--alternatives", action="store_true")
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--threads", type=int, default=1)
    args = p.parse_args()
    recipes = read(REV / ("other-versions.json" if args.alternatives else "recipes.json"))
    queue = read(REV / "queue.json")
    targets = {}
    for k in args.keys:
        selected = [k] if k in recipes else [x for x in recipes if recipes[x].get("group") == k]
        if not selected:
            p.error(f"No recipe or group matching {k!r}")
        for key in selected:
            if key not in queue:
                raise KeyError(key)
            targets[key] = dict(family=queue[key]["family"], **recipes[key])
    if not targets:
        p.error("No recipes selected")
    directory = (REV / "passes" / stem(args.tag)).resolve()
    if not directory.is_relative_to(REV) or directory == REV:
        p.error("Use a child of the revision folder")
    directory.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as p:
        res = list(p.map(lambda key: run(args, key, targets[key]), targets))
    sys.exit(0 if all(res) else 1)
