"""Check the two saved Blender files, 23 muscle pairs and 0192 front/back renders."""
import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_body_v3 import CAMERAS, MPFB_LOCAL_TARGETS
from region_map import FINE_23


def require(ok, what):
    if not ok:
        raise RuntimeError(what)


def pixels(img):
    width, height = img.size
    array = np.empty(width * height * 4, dtype=np.float32)
    img.pixels.foreach_get(array)
    return array.reshape((height, width, 4))[::-1, :, :3]


def check_project(path, engine):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    require(bpy.context.scene.render.engine == engine, f"Wrong engine in {path}")
    body = bpy.data.objects["BodyV3 · Clean Muscular MPFB"]
    require(json.loads(body["mpfb_local_targets_json"]) == dict(MPFB_LOCAL_TARGETS), "Stale body preset")
    require(body.modifiers["Subdivision"].render_levels == 2, "Check subdivision")
    require(not bpy.data.actions, "Expected a static asset")
    rig = body.find_armature()
    for side in ("L", "R"):
        bones = rig.pose.bones
        elbow = bones[f"lowerarm01.{side}"].head
        wrist = bones[f"wrist.{side}"].head
        middle = bones[f"finger3-1.{side}"].head
        alignment = (wrist - elbow).normalized().dot((middle - wrist).normalized())
        require(alignment > 0.88, f"{side} palm folded back at the wrist: {alignment}")
    images = {im.name: im for im in bpy.data.images if im.name.startswith("v3_")}
    require(len(images) == 11, f"Missing map in {path}")
    for name, img in images.items():
        require(img.packed_file and img.packed_file.size and tuple(img.size) == (2048, 2048), name)
    for mat in bpy.data.materials:
        if mat.name.startswith("V3_"):
            require(not any(n.type in ("NORMAL_MAP", "BUMP") for n in mat.node_tree.nodes), mat.name)
    print(f"Verified {path.name} / {engine} / 11 packed maps")
    return images


def region_coverage(images):
    left = pixels(images["v3_side_cov_2k"])[:, :, 0] > 0.5
    counts = {}
    for i, name in enumerate(FINE_23):
        pack, channel = divmod(i, 3)
        if channel == 0:
            masks = pixels(images[f"v3_region_pack_{pack}"])
        mask = masks[:, :, channel] > 0.5
        nl, nr = int((left & mask).sum()), int((~left & mask).sum())
        require(min(nl, nr) > 0, f"Empty UV region: {name}")
        counts[name] = [nl, nr]
    return counts


def render_check(root, size):
    report = {}
    prefixes = ("01_shape_only", "02_region_id", "03_lines_only", "04_cycles_bench",
                "05_cycles_pulldown", "06_eevee_bench", "07_eevee_pulldown", "08_0192_L", "08_0192_R")
    for prefix in prefixes:
        for view in CAMERAS:
            path = root / f"{prefix}_{view}.png"
            img = bpy.data.images.load(str(path), check_existing=False)
            require(tuple(img.size) == (size, size), path.name)
            if prefix.startswith("08_") and view != "three_quarter":
                img.colorspace_settings.name = "Non-Color"
                rgb = pixels(img)
                red = rgb[:, :, 0] - rgb[:, :, 1:].max(axis=2) > 23 / 255
                on_right = (view == "front") == prefix.endswith("_L")
                halves = [int(m.sum()) for m in np.array_split(red, 2, axis=1)]
                working, other = halves[int(on_right)], halves[int(not on_right)]
                require(working > 0 and other <= max(3, working * .002), f"{path.name} {halves}")
                report[path.stem] = {"active": working, "opposite": other}
            bpy.data.images.remove(img)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--size", type=int, default=1024)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    out = args.out.resolve()
    check_project(out / "body_v3_eevee.blend", "BLENDER_EEVEE_NEXT")
    maps = check_project(out / "body_v3_study.blend", "CYCLES")
    report = {"uv_texels_L_R": region_coverage(maps), "red_pixels": render_check(out, args.size)}
    (out / "verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(report["red_pixels"])
