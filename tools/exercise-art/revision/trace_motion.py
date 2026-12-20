"""Numerical pose inspection at every exposure, independent of the viewing angle.

The trace contains joint centres, prop positions and signed travel. It is useful
to distinguish keyframe sampling errors from real pose defects, and is never a
substitute for the evaluated skin checks in a full render.
"""

import argparse
from dataclasses import replace
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import ART, COVER, DATA, REV, base_exercise, display_mask, read, write
from inputs import Handoff, stem
from revisions import install_series, install_v2
import studio


def inspect_surfaces(scene, body, frames):
    from checks import geometry, segmentation, SkinPatches, signed

    body.modifiers["Subdivision"].levels = body.modifiers["Subdivision"].render_levels
    solids = [o for o in scene.objects if o.type == "MESH" and "solid" in o]
    found = {}
    for i in frames:
        scene.frame_set(i)
        mesh, p = geometry(body)
        if not found:
            ids, parts = segmentation(body, mesh)
            import numpy as np

            faces = np.empty((len(mesh.loop_triangles), 3), np.int32)
            mesh.loop_triangles.foreach_get("vertices", faces.ravel())
            for side in ("L", "R"):
                region = "leg." + side
                mask = np.zeros(len(p), dtype=bool)
                mask[ids[region]] = True
                vertices, local = np.unique(faces[mask[faces].sum(axis=1) >= 2], return_inverse=True)
                parts[region] = vertices, local.reshape((-1, 3))
        detail = {}
        for obj in solids:
            distances = signed(p, obj)
            if obj.name == "Wall":
                for region in ("trunk", "head", "fore.L", "upper.L", "hand.L"):
                    detail["wall." + region] = round(1000 * float(distances[ids[region]].min()), 2)
            if distances.min() > -0.002:
                continue
            for name, mask in ids.items():
                if len(mask) and distances[mask].min() < -0.002:
                    detail[f"{name} / {obj.name}"] = round(float(-1000 * distances[mask].min()), 2)
        patches = SkinPatches(p, parts, {})
        for s in ("L", "R"):
            for region in ("hand", "foot", "leg", "head"):
                name = region + "." + s if region != "head" else region
                detail[name + " height"] = round(float(1000 * p[ids[name], 2].min()), 2)
            if "leg." + s in parts and "hand." + s in parts:
                leg = patches["leg." + s]
                detail["grip into shin." + s] = round(1000 * patches.overlap("hand." + s, "leg." + s), 2)
                detail["palm to shin." + s] = round(
                    1000 * min(leg.bvh.find_nearest(v)[3] for v in patches["hand." + s].xyz[::11]), 2
                )
            for a, b in (("upper." + s, "trunk"), ("fore." + s, "trunk"), ("fore." + s, "upper." + s)):
                if a in parts and b in parts:
                    d = 1000 * patches.overlap(a, b)
                    if d > 2:
                        detail[a + "/" + b] = round(d, 2)
        found[i] = detail
    return found


def trace(key, recipe, dest, inspect=()):
    import upper
    import series_blender
    from profiles import install
    from series_input import load_item, exercise

    scene, pose, body = studio.open_studio(ART / "body-v3-v3")
    if read(REV / "queue.json")[key]["family"] == "v2":
        ex = base_exercise(Handoff(DATA), key)
        install(key)
        ex = replace(
            ex, params={**ex.params, **recipe.get("params", {})}, weights=recipe.get("weights", ex.weights)
        )
        install_v2(ex, recipe)
        # A study has no skin/QA output. Retain the actor from the template factory.
        actors = []
        original = upper.check
        try:
            upper.check = lambda *args: actors.append(args[4])
            drive, _, _, _ = upper.build(scene, pose, body, ex, dest.parent)
        finally:
            upper.check = original
        (actor,) = actors
    else:
        item = load_item(COVER / "plan.json", key)
        design = item["design"]
        for field in ("side", "poses", "margin", "lens", "hold"):
            if field in recipe:
                design[field] = recipe[field]
        design.setdefault("params", {}).update(recipe.get("params", {}))
        ex = exercise(Handoff(DATA), key, item)
        ex = replace(ex, weights=recipe.get("weights", ex.weights))
        install_series(display_mask(ex, design, recipe), design, recipe)
        actor, drive = series_blender.create(scene, pose, body, ex, design)

    def point(v):
        return [round(z * 1000, 2) for z in v]

    parts = {
        "sh": "upperarm01",
        "el": "lowerarm01",
        "w": "wrist",
        "hip": "upperleg01",
        "k": "lowerleg01",
        "ank": "foot",
    }

    def joint(name):
        return point(pose.rig.matrix_world @ pose.rig.pose.bones[name].head)

    rows = []
    for i in range(1, 91):
        scene.frame_set(i)
        row = {"travel": float(drive["travel"]), "head": joint("head")}
        for s in ("L", "R"):
            row.update({k + s: joint(b + "." + s) for k, b in parts.items()})
        for side, g in actor.gear.grips.items():
            row["grip" + side] = point(g.target.matrix_world.translation)
        for name in ("bar", "load", "ball"):
            obj = getattr(actor, name, None)
            if hasattr(obj, "matrix_world"):
                row[name] = point(obj.matrix_world.translation)
        if recipe.get("cloth") or key.startswith("towel-"):
            rods = getattr(actor, "ties", None) or getattr(actor, "straps", None)
            if rods:
                row["towel"] = [round(2000 * t["half"][2] * t.scale.z, 3) for t in rods.values()]
        rows.append(row)
    detail = inspect_surfaces(scene, body, inspect) if inspect else {}
    write(
        dest,
        {
            "key": key,
            "template": type(actor).__module__ + "." + type(actor).__name__,
            "frames": rows,
            "inspection": detail,
        },
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("tag")
    cli.add_argument("key")
    cli.add_argument("--recipes", default="recipes")
    cli.add_argument("--inspect", nargs="+", type=int, default=[])
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    key = stem(args.key)
    trace(
        key,
        read(REV / (stem(args.recipes) + ".json"))[key],
        REV / "traces" / stem(args.tag) / (key + ".json"),
        args.inspect,
    )
