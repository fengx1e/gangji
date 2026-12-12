"""Render release frames only from the 90-frame checked motion scene."""

import sys

sys.dont_write_bytecode = True
import argparse
import hashlib
import json
import shutil
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pulldown import BODY, camera, still, travel, v3


def use_eevee(scene, body):
    # Reuse exactly the same rig, action and packed maps as Cycles.
    v3.configure_eevee_next(scene)
    scene.eevee.taa_render_samples = 32
    floor = bpy.data.objects["StudioFloor"]
    floor.hide_render = True
    floor.hide_viewport = True
    disc = v3.make_eevee_contact_shadow_disc(scene, bpy.data.collections["FloorCol"])
    disc.location.y = -0.45
    # Preserve the V3 cel-light setup; lights also reach the equipment.
    for name, energy in (
        ("KeySoftbox", 460),
        ("FillSoftbox", 110),
        ("EdgeRimLight", 240),
        ("BackKeySoftbox", 380),
        ("OverheadContactSoftbox", 0),
    ):
        light = bpy.data.objects[name]
        light.data.energy = energy
        light.light_linking.receiver_collection = None
    maps = {i.name: i for i in bpy.data.images}
    maps.update(lines=maps["v3_lines_2k"], side_cov=maps["v3_side_cov_2k"])
    from pulldown import DEFAULT

    v3.assign_material(body, v3.make_v3_two_tier_material("0197 · Eevee", maps, DEFAULT, cel_shaded=True))


def render(root, style, stage):
    report = json.loads((root / "qa-report.json").read_text(encoding="utf8"))
    if not report["passed"] or len(report["frames"]) != 90 or report["violations"]:
        raise RuntimeError("Full motion QA is required")
    project = root / "ex_0197.blend"
    if hashlib.sha256(project.read_bytes()).hexdigest() != report["blend_sha256"]:
        raise RuntimeError("Scene has changed since QA")
    bpy.ops.wm.open_mainfile(filepath=str(project), load_ui=False)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.render.use_persistent_data = True
    camera(scene, "main")
    dest = root / style
    dest.mkdir(exist_ok=True)
    if style == "eevee":
        body = bpy.data.objects[BODY]
        use_eevee(scene, body)
        v3.prepare_study(scene, body)
        bpy.ops.wm.save_as_mainfile(filepath=str(root / "ex_0197-eevee.blend"))
    else:
        v3.configure_cycles_gpu(scene, 64)
    if stage != "animation":
        for f, label in [(1, "start"), (16, "middle"), (31, "bottom")]:
            scene.frame_set(f)
            for view in ("main", "side"):
                still(scene, dest / f"{view}-{label}.png", view, 1024, 64)
    if stage == "stills":
        return
    frames = dest / "frames"
    frames.mkdir(exist_ok=True)
    # Repeated holds and identical return samples are rasterized once. The
    # key uses the full scalar stroke rather than rounding it to a frame bin.
    seen = {}
    for f in range(1, 91):
        scene.frame_set(f)
        u = float(bpy.data.objects["0197 · Stroke"]["travel"])
        if abs(u - travel(f)) > 1e-6:
            raise ValueError(f"Stroke changed at {f}")
        path = frames / f"{f:03}.png"
        if u in seen:
            shutil.copyfile(seen[u], path)
        else:
            still(scene, path, "main", 720, 32)
            seen[u] = path
        print("FRAME", style, f, "/ 90", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--stage", choices=("stills", "animation", "all"), default="all")
    ap.add_argument("--style", choices=("cycles", "eevee", "both"), default="both")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for style in ["cycles", "eevee"] if args.style == "both" else [args.style]:
        render(args.out.resolve(), style, args.stage)
