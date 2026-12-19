"""Investigate a specific mesh contact, without producing a release receipt."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from study_views import ART, DATA, REV, Handoff, read, base_exercise, install, replace, install_v2, studio
from qa_check import geometry, segmentation, signed
import upper


def diagnose(scene, pose, body, control, template, out):
    for f in frames:
        scene.frame_set(int(f))
        studio.update()
        mesh, xyz = geometry(body)
        ids, _ = segmentation(body, mesh)
        for obj in scene.objects:
            if obj.type != "MESH" or not obj.name.startswith(match):
                continue
            print(
                "PROBE",
                f,
                obj.name,
                tuple(round(v, 3) for v in obj.matrix_world.translation),
                tuple(round(v, 3) for v in obj.dimensions),
            )
            for patch, ii in ids.items():
                if not len(ii):
                    continue
                points = xyz[ii]
                distances = signed(points, obj)
                i = distances.argmin()
                if distances[i] < 0.055:
                    print(
                        "PROBE",
                        patch,
                        round(distances[i] * 1000, 2),
                        tuple(round(float(v), 3) for v in points[i]),
                    )
        print(
            "PROBE arm",
            [
                tuple(round(v, 3) for v in pose.bone_world_head(b + ".L"))
                for b in ("upperarm01", "lowerarm01", "wrist")
            ],
        )


if __name__ == "__main__":
    key, match, *frames = sys.argv[sys.argv.index("--") + 1 :]
    scene, pose, body = studio.open_studio(ART / "body-v3-v3")
    ex = base_exercise(Handoff(DATA), key)
    install(key)
    recipe = read(REV / "recipes.json")[key]
    ex = replace(
        ex, params={**ex.params, **recipe.get("params", {})}, weights=recipe.get("weights", ex.weights)
    )
    install_v2(ex, recipe)
    upper.check = diagnose
    upper.build(scene, pose, body, ex, None)
