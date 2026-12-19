"""Compare original camera options without encoding any video or creating a QA report."""
import argparse
from dataclasses import replace
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import ART, DATA, REV, base_exercise, read
from inputs import Handoff, stem
from profiles import install
from revisions import install_v2

import series_blender
import studio


def raw_series(key, recipe):
    from evidence import COVER, display_mask
    from revisions import install_series
    from series_input import load_item, exercise

    scene, pose, body = studio.open_studio(ART / "body-v3-v3")
    item = load_item(COVER / "plan.json", key)
    design = item["design"]
    design.setdefault("params", {}).update(recipe.get("params", {}))
    ex = exercise(Handoff(DATA), key, item)
    ex = replace(ex, weights=recipe.get("weights", ex.weights))
    ex = display_mask(ex, design, recipe)
    install_series(ex, design, recipe)
    series_blender.create(scene, pose, body, ex, design)
    return scene, body, ex, recipe.get("side", design.get("side", "L" if ex.unilateral else "both"))


def study(key, views, frame, target, alternative=False):
    import upper
    recipe = read(REV / ("other-versions.json" if alternative else "recipes.json")).get(key, {})
    if read(REV/"queue.json")[key]["family"] != "v2":
        scene, body, ex, side = raw_series(key, recipe)
        return render_views(scene, body, ex, recipe, side, target, views, frame)
    scene, pose, body = studio.open_studio(ART / "body-v3-v3")
    ex = base_exercise(Handoff(DATA), key)
    install(key)
    ex = replace(ex, params={**ex.params, **recipe.get("params", {})}, weights=recipe.get("weights", ex.weights))
    install_v2(ex, recipe)
    # Use the same factory as the production renderer, including free weights
    # and floor exercises. Study frames have no QA report or release receipt.
    original = upper.check
    try:
        upper.check = lambda *args: None
        _, _, _, side_at = upper.build(scene, pose, body, ex, target)
    finally:
        upper.check = original
    render_views(scene, body, ex, recipe, side_at(frame), target, views, frame)


def render_views(scene, body, ex, recipe, side, target, views, frame):
    studio.eevee(scene, 0)
    studio.material(body, ex, side)
    scene.eevee.taa_render_samples = 6
    target.mkdir(parents=True, exist_ok=False)
    for az, el in views:
        study = dict(recipe, view=(az, el))
        series_blender.compose(scene, body, study, (1, frame, 38), True)
        scene.frame_set(frame)
        out = target / f"{az:03d}-{el:02d}.png"
        studio.render_raw(scene, out, 384)
        studio.composite(out, studio.BRIGHT)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("tag")
    cli.add_argument("key")
    cli.add_argument("angles", nargs="+", help="One AZ,EL pair per view, in degrees")
    cli.add_argument("--frame", type=int, default=19)
    cli.add_argument("--alternatives", action="store_true")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    target = (REV / "study" / stem(args.tag) / stem(args.key)).resolve()
    if not target.is_relative_to(REV):
        raise ValueError("Choose a preview directory")
    study(args.key, [tuple(map(int, s.split(","))) for s in args.angles], args.frame, target, args.alternatives)
