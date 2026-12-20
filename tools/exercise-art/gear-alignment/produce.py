"""Run the existing isolated rendering/encoding pipeline with optional gear rigs."""
import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(HERE.parent / "revision")]
import run as pipeline
from evidence import REV, read
from inputs import stem
from gear_checks import measure

original_audit = pipeline.audit


def audit(key, folder, recipe):
    result = original_audit(key, folder, recipe)
    extra = measure(read(folder / "qa-report.json"), recipe)
    if extra:
        result["mechanism"]["gear"] = extra
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("tag")
    parser.add_argument("mode", choices=("check", "study", "full"))
    parser.add_argument("keys", nargs="+")
    parser.add_argument("--alternatives", action="store_true")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--threads", type=int, default=1)
    args = parser.parse_args()
    work = (REV / "passes" / stem(args.tag)).resolve()
    if not work.is_relative_to(REV / "passes"):
        raise ValueError("Use an isolated tag")
    recipes = read(REV / ("other-versions.json" if args.alternatives else "recipes.json"))
    queue = read(REV / "queue.json")
    targets = {stem(k): dict(family=queue[k]["family"], **recipes[k]) for k in args.keys}
    if len(targets) != len(args.keys):
        parser.error("Duplicate keys")
    work.mkdir(parents=True, exist_ok=True)
    pipeline.HERE = HERE
    pipeline.audit = audit

    def execute(key):
        # Parallel evaluation of a single rig can reorder hand/forearm
        # constraints. Parallelize separate Blender processes instead.
        recipe = targets[key]
        settings = argparse.Namespace(**vars(args))
        if recipe.get("gear") in {"arc", "back_pin", "back_plate"}:
            settings.threads = 1
        return pipeline.run(settings, key, recipe)

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        passed = list(pool.map(execute, targets))
    return 0 if all(passed) else 1


if __name__ == "__main__":
    sys.exit(main())
