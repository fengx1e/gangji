"""Inspect the posed meshes and joints of one render. Does not create release evidence."""

from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from study_views import (
    ART,
    DATA,
    REV,
    Handoff,
    read,
    base_exercise,
    install,
    replace,
    install_v2,
    studio,
    series_blender,
)
from evidence import COVER
import upper
from qa_check import geometry, segmentation, signed
from checks import Patch
import numpy as np


def point(a):
    return ",".join(str(round(float(x) * 1000)) for x in a)


def diagnose(scene, pose, body, control, template, out):
    print(
        "PROBE",
        key,
        point([pose.upper_arm_len, pose.lower_arm_len, pose.upper_leg_len, pose.lower_leg_len]),
    )
    body.modifiers["Subdivision"].levels = body.modifiers["Subdivision"].render_levels
    for f in frames:
        scene.frame_set(int(f))
        studio.update()
        mesh, xyz = geometry(body)
        ids, parts = segmentation(body, mesh)

        def part(name):
            if name not in parts:
                t = np.empty((len(mesh.loop_triangles), 3), np.int32)
                mesh.loop_triangles.foreach_get("vertices", t.ravel())
                region = t[np.isin(t, ids[name]).sum(axis=1) >= 2]
                verts, local = np.unique(region, return_inverse=True)
                parts[name] = (verts, local.reshape((-1, 3)))
            return Patch(xyz, parts[name])

        def gap(a, b):
            patch = part(b)
            other = part(a)
            d, v, target = min(
                ((h[3], v, h[0]) for v in xyz[ids[a]][::11] for h in [patch.bvh.find_nearest(v)]),
                key=lambda p: p[0],
            )
            return (round(d * 1000, 1), round(1000 * other.overlap(patch), 1), point(v), point(target))

        print("PROBE", f, round(control["travel"], 2))
        if hasattr(template, "foot_measurements"):
            print(
                "PROBE goals",
                *[
                    point(template.foot_measurements(control["travel"], s)[0].matrix_world.translation)
                    for s in ("R", "L")
                ],
            )
        for s in ("R", "L"):
            vals = " ".join(
                point(pose.bone_world_head(n + "." + s))
                for n in ("upperarm01", "lowerarm01", "wrist", "upperleg01", "lowerleg01", "foot")
            )
            print(
                "PROBE",
                s,
                vals,
                "floor",
                point([xyz[ids[x + "." + s], 2].min() for x in ("hand", "leg", "foot", "upper", "fore")]),
                "upper-trunk",
                round(part("upper." + s).overlap(part("trunk")) * 1000, 2),
            )
        for a, b in pairs:
            if b.startswith("@"):
                obj = next(o for o in scene.objects if o.name.startswith(b[1:].replace("_", " ")))
                records = []
                for region in ids:
                    bodypart = xyz[ids[region]]
                    distance = signed(bodypart, obj)
                    i = np.argmin(distance)
                    if distance[i] < 0.03:
                        records.append((region, round(1000 * float(distance[i]), 1), point(bodypart[i])))
                print("PROBE contact", obj.name, records)
            else:
                print("PROBE", a, b, gap(a, b))


if __name__ == "__main__":
    key, samples, *targets = sys.argv[sys.argv.index("--") + 1 :]
    frames = samples.split(",")
    pairs = [t.split("/") for t in targets]
    scene, pose, body = studio.open_studio(ART / "body-v3-v3")
    recipe = read(REV / "recipes.json")[key]
    if read(REV / "queue.json")[key]["family"] == "v2":
        ex = base_exercise(Handoff(DATA), key)
        install(key)
        ex = replace(ex, params={**ex.params, **recipe.get("params", {})})
        install_v2(ex, recipe)
        upper.check = diagnose
        upper.build(scene, pose, body, ex, None)
    else:
        from revisions import install_series
        from series_input import load_item, exercise

        item = load_item(COVER / "plan.json", key)
        design = item["design"]
        design.setdefault("params", {}).update(recipe.get("params", {}))
        ex = exercise(Handoff(DATA), key, item)
        install_series(ex, design, recipe)
        actor, control = series_blender.create(scene, pose, body, ex, design)
        diagnose(scene, pose, body, control, actor, None)
