"""Use the original renderer in an isolated process, with the local revision recipe."""
import argparse
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import ART, COVER, DATA, REV, base_exercise, display_mask, read
from inputs import Handoff, stem


def series(args, recipe):
    import series_blender
    import series_input
    from revisions import install_series

    item = series_input.load_item(COVER / "plan.json", args.key)
    design = item["design"]
    if "view" in recipe:
        design.pop("detail", None)
        design["view"] = recipe["view"]
    for field in ("side", "poses", "margin", "lens", "hold"):
        if field in recipe:
            design[field] = recipe[field]
    design["params"] = {**design.get("params", {}), **recipe.get("params", {})}
    ex = series_input.exercise(Handoff(DATA), args.key, item)
    if recipe.get("weights"):
        ex = replace(ex, weights=recipe["weights"])
    ex = display_mask(ex, design, recipe)
    install_series(ex, design, recipe)
    series_blender.load_item = lambda path, key: item
    series_blender.exercise = lambda data, key, i: ex
    opts = SimpleNamespace(key=args.key, data=DATA, body=ART / "body-v3-v3", plan=COVER / "plan.json",
                           out=args.out, sample=args.mode == "study", check_only=args.mode == "check",
                           require_clean=args.mode == "full")
    series_blender.render(opts)


def v2(args, recipe):
    import run_blender
    from revisions import install_v2

    key = args.key
    ex = base_exercise(Handoff(DATA), key)
    from profiles import install
    install(key)
    ex = replace(ex, params={**ex.params, **recipe.get("params", {})}, weights=recipe.get("weights", ex.weights))
    install_v2(ex, recipe)
    run_blender.Handoff = lambda _: SimpleNamespace(exercise=lambda k: ex)
    sys.argv = ["blender", "--", "--key", key, "--data", str(DATA),
                "--body", str(ART / "body-v3-v3"), "--out", str(args.out)]
    if args.mode == "check":
        sys.argv.append("--check-only")
    elif args.mode == "study":
        sys.argv.append("--proof-only")
    run_blender.main()


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--key", required=True)
    cli.add_argument("--mode", choices=("check", "study", "full"), required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not args.out.resolve().is_relative_to(REV):
        raise ValueError("Use the preview tree")
    recipe = read(args.out / (stem(args.key) + ".recipe.json"))
    if recipe.get("cage") or recipe.get("sample_path"):
        from path_samples import install

        install(recipe)
    mixing = "mix" in recipe and args.mode == "full"
    if mixing:
        from highlight_mix import install, verify

        records = install(recipe["mix"])
    if recipe["family"] == "v2":
        v2(args, recipe)
    else:
        series(args, recipe)
    if mixing:
        from evidence import write

        path = args.out / stem(args.key) / "qa-report.json"
        qa = read(path)
        qa["region_gains_LR"] = [records[i] for i in range(1, 91)]
        qa["mix"] = recipe["mix"]
        verify(qa, recipe["mix"])
        write(path, qa)


if __name__ == "__main__":
    main()
