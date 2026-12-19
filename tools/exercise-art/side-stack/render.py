"""Blender entry point. One isolated process and one audited variant per invocation."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from batch import ART, exercise, worklist

import lever_frame
import pulley_body
import run_blender
import studio
from rigging import bind
from stations import SELECTORS


def choose(ex):
    if worklist()[ex.key]["group"] == "单组与助力":
        from single import station
        return station(ex)
    if ex.key == "ex_0007":
        from profiles import install
        install(ex.key)
        from differential import Alternating
        return Alternating
    if ex.asset_group == "lever_station":
        return SELECTORS[lever_frame.machine_template(ex)]
    if ex.asset_group == "cables":
        return SELECTORS[pulley_body.cable_constructor(ex)]
    raise ValueError("Not a supported fixed machine")


def study(ex, constructor, dest):
    """Quick composition previews only. Never emit a QA report or final media."""
    scene, pose, body = studio.open_studio(ART / "body-v3-v3")
    t = constructor(scene, pose, body, ex)
    control = bind(scene, pose, body, t.pf, t.sample, t.goals, t.alternating, False, t.balanced)
    t.camera(scene)
    studio.eevee(scene, 0)
    scene.eevee.taa_render_samples = 8
    dest.mkdir(parents=True, exist_ok=True)
    rows = []
    poses = getattr(t, "poses", (1, 23, 68) if t.alternating else (1, 19, 38))
    if "--views" in sys.argv:
        f = poses[1]
        scene.frame_set(f)
        studio.material(body, ex, "L" if t.alternating or getattr(t, "one", False)
                        or getattr(t, "single", False) else "both")
        housing = next(o for o in scene.objects if o.get("selector_housing"))
        inward = 1 if housing.location.x < 0 else -1
        for name, pos in [("overhead", (0, -0.16, 8)), ("side", (7 * inward, -0.21, 1.285))]:
            lever_frame.frame_station(scene, pos, (0, -0.14, 0.77), 95)
            scene.frame_set(f)
            file = dest / (name + ".png")
            studio.render_raw(scene, file, 900)
            studio.composite(file, studio.BRIGHT)
        return
    for f in poses:
        scene.frame_set(f)
        t.stroke = control["travel"]
        studio.material(body, ex, ("R" if f > 45 else "L") if t.alternating else "L" if getattr(t, "one", False) or getattr(t, "single", False) else "both")
        file = dest / f"{f:03d}.png"
        studio.render_raw(scene, file, 540)
        studio.composite(file, studio.BRIGHT)
        rows.append({"frame": f, "stroke": t.stroke, "sync": t.sync_errors(), **t.sample_metrics(None, None)})
    (dest / "composition.json").write_text(json.dumps(rows, indent=2), encoding="utf8")


def main():
    key = sys.argv[sys.argv.index("--key") + 1]
    ex = exercise(worklist()[key])
    constructor = choose(ex)
    if "--study" in sys.argv:
        study(ex, constructor, Path(sys.argv[sys.argv.index("--out") + 1]) / key)
        return

    def selected(request):
        if request is not ex:
            raise ValueError("Unexpected motion request")
        return constructor

    # Keep motion-v2's original full geometry, material and animation gates.
    run_blender.Handoff = lambda _: SimpleNamespace(exercise=lambda _: ex)
    if ex.asset_group == "lower_lever":
        import lower_station
        lower_station.lower_template = selected
    elif ex.asset_group == "sled_station":
        import sled_frame
        sled_frame.sled_template = selected
    elif ex.asset_group == "bodyweight_rack":
        import rack_frame
        rack_frame.rack_template = selected
    elif ex.asset_group == "lever_station":
        lever_frame.machine_template = selected
    else:
        pulley_body.cable_constructor = selected
    run_blender.main()


if __name__ == "__main__":
    main()
