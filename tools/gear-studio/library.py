"""Publish Blender collection assets. Leave cameras and studio objects outside the asset."""

import argparse
import json
import sys
import uuid
from pathlib import Path

import bpy
from mathutils import Vector

if not bpy.app.background:
    raise RuntimeError("Run in a new background Blender process")
here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, default=here.parents[1] / "build/gear-v3")
parser.add_argument("keys", nargs="*")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
root = args.out.resolve()
folder = root / "library"
folder.mkdir(parents=True, exist_ok=True)
items = json.loads((here / "models.json").read_text("utf8"))
groups = json.loads((root / "catalog.json").read_text("utf8"))
if set(groups) != {item["key"] for item in items} or set(args.keys) - set(groups):
    raise ValueError("Check scene keys and run gallery.mjs --groups")

# Stable UUIDs let users replace the local library without losing catalog associations. The seed keeps the
# repository's name from before the rename (gangji): a new seed would give every catalog a new UUID.
cats = {
    s: str(uuid.uuid5(uuid.NAMESPACE_URL, "https://github.com/fengx1e/gangji/gear/" + s))
    for s in sorted(set(groups.values()))
}
lines = ["VERSION 1", ""] + [f"{uid}:{group}:{group}" for group, uid in cats.items()]
(folder / "blender_assets.cats.txt").write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")


def publish(spec):
    key = spec["key"]
    group = groups[key]
    bpy.ops.wm.open_mainfile(
        filepath=str(root / "models" / (key + ".blend")), load_ui=True, use_scripts=False
    )
    scene = bpy.context.scene
    if scene["inspection"] != spec["check"] or scene["reference"] != spec["reference"]:
        raise ValueError("Stale source: " + key)
    children = list(scene.collection.children)
    collection = bpy.data.collections.new(spec["title"])
    scene.collection.children.link(collection)
    for child in children:
        if child.name.startswith(("01 | ", "02 | ")):
            collection.children.link(child)
            scene.collection.children.unlink(child)
    parts = set(collection.all_objects)
    if not parts or parts != {o for o in scene.objects if "part" in o}:
        raise RuntimeError("Check object ownership: " + key)
    # The model's origin on drag-and-drop is the centre of its footprint.
    pts = [o.matrix_world @ Vector(v) for o in parts for v in o.bound_box]
    centre = [(max(p[i] for p in pts) + min(p[i] for p in pts)) * 0.5 for i in (0, 1)]
    ground = json.loads((root / "audit" / (key + ".json")).read_text("utf8"))["bottom"]
    collection.instance_offset = (*centre, ground)
    collection["gear_key"] = key
    collection["reference"] = spec["reference"]
    collection["inventory_status"] = scene["inventory_status"]
    collection["handholds"] = spec["handholds"]
    if "supportReference" in spec:
        collection["support_reference"] = spec["supportReference"]
    collection.asset_mark()
    meta = collection.asset_data
    meta.catalog_id = cats[group]
    meta.author = "来硬的 LaiYingDe"
    meta.description = spec["check"]
    for name in (group, key, {"plate": "挂片式", "pin": "插片式"}.get(spec["type"])):
        if name:
            meta.tags.new(name)
    with bpy.context.temp_override(id=collection):
        bpy.ops.ed.lib_id_load_custom_preview(filepath=str(root / "renders" / (key + ".png")))
    preview = collection.preview
    if not preview or min(preview.image_size) < 80:
        raise RuntimeError("Missing preview for " + key)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / (key + ".blend")), compress=True)
    print("LIBRARY", key, len(parts), tuple(preview.image_size), flush=True)


for item in items:
    if not args.keys or item["key"] in args.keys:
        publish(item)
