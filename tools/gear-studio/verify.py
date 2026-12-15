"""Reopen editable scenes in a fresh background instance and check both camera projections."""

import argparse
import hashlib
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector

here = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(here))
from check import inspect_parts
from clearance import clearance
from grips import inspect_grips
from sightlines import visible

if not bpy.app.background:
    raise RuntimeError("Run in a new background Blender process")
parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, default=here.parents[1] / "build/gear-v3")
parser.add_argument("--library", action="store_true", help="Check the packaged Blender assets")
parser.add_argument("keys", nargs="*")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
root = args.out.resolve()
folder = root / ("library" if args.library else "models")
if args.library:
    groups = json.loads((root / "catalog.json").read_text("utf8"))
    catalogs = {
        group: uid
        for line in (folder / "blender_assets.cats.txt").read_text("utf8").splitlines()
        if line.count(":") == 2
        for uid, group, _ in [line.split(":")]
    }

specs = json.loads((here / "models.json").read_text("utf8"))
unknown = set(args.keys) - {spec["key"] for spec in specs}
if unknown:
    parser.error("Unknown scene(s) " + ", ".join(sorted(unknown)))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(spec):
    key = spec["key"]
    blend = folder / (key + ".blend")
    info = json.loads((root / "audit" / (key + ".json")).read_text("utf8"))
    errors = info["issues"] + [str(item) for item in info["ends"]]

    def require(ok, note):
        if not ok:
            errors.append(note)

    bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False, use_scripts=False)
    sc = bpy.context.scene
    require(not bpy.data.libraries, "Linked libraries")
    require(
        not [i.name for i in bpy.data.images if i.source == "FILE" and not i.packed_file],
        "Unpacked image",
    )
    require(
        sc.get("reference") == spec["reference"] and sc.get("inspection") == spec["check"],
        "Stale reference",
    )
    require(sc.camera and sc.camera.name == "Camera | primary", "Active camera")
    objects = [o for o in sc.objects if "part" in o]
    if args.library:
        assets = [c for c in bpy.data.collections if c.asset_data]
        require(len(assets) == 1, "Collection asset")
        if assets:
            collection = assets[0]
            require(set(collection.all_objects) == set(objects), "Asset part membership")
            require(collection.get("gear_key") == key and collection.name == spec["title"], "Asset name")
            require(collection.get("inventory_status") == sc.get("inventory_status"), "Asset status")
            require(collection.get("handholds") == spec["handholds"], "Asset grip count")
            require(collection.get("support_reference") == spec.get("supportReference"), "Asset sources")
            require(collection.asset_data.catalog_id == catalogs[groups[key]], "Catalog")
            require(collection.preview and min(collection.preview.image_size) >= 80, "Asset thumbnail")
            require(abs(collection.instance_offset.z - info["bottom"]) < 0.0001, "Asset origin")

    require(Counter(o["part"] for o in objects) == info["counts"], "Object list")
    require(
        info["components_expected"] == spec.get("pieces", 1) == len(info["components"]), "Assembly count"
    )
    for part, count in spec.get("require", {}).items():
        require(info["counts"].get(part, 0) == count, "Expected " + part)
    require(
        info["primary"] == spec["primary"] and info["secondary"] == spec["secondary"], "Camera recipe"
    )
    require(all(o.active_material and not o.hide_render for o in objects), "Material or visibility")
    require(len([o for o in sc.objects if o.type == "LIGHT"]) >= 3, "Lighting")
    require(sc.render.resolution_x == sc.render.resolution_y, "Aspect ratio")
    dg = bpy.context.evaluated_depsgraph_get()
    clashes = clearance(objects, dg)
    errors.extend(c for c in clashes if c not in errors)
    require(sc.get("inventory_status") == ("reserve" if spec.get("parked") else "active"), "Status")
    require(sc.get("support_reference") == spec.get("supportReference"), "Extra reference")
    for forbidden in spec.get("exclude", []):
        require(forbidden not in info["counts"], "Unexpected " + forbidden)
    # Recompute against reopened geometry. Object iteration order differs in a packaged collection.
    grasps = inspect_grips(objects, dg)
    require(len(grasps) == spec["handholds"] == len(info["grips"]), "Handhold count")
    require(not any(g["obstacles"] for g in grasps), "Hand clearance")
    saved = {g["name"]: g for g in info["grips"]}
    for g in grasps:
        old = saved.get(g["name"], {})
        require(old.get("part") == g["part"], "Grip name " + g["name"])
        for item in ("axis", "palm", "center"):
            require((Vector(old.get(item, (0, 0, 0))) - Vector(g[item])).length < 0.001, "Grip " + item)
        for item in ("diameter", "length"):
            require(abs(old.get(item, 0) - g[item]) < 0.001, "Grip " + item)
    scores = visible(objects, dg, grasps, [spec["primary"], spec["secondary"]])
    for g, a, b in zip(grasps, *scores):
        require(max(a, b) >= 0.6, "Grip visibility " + g["name"])
    points, reopened = inspect_parts(objects, dg)
    require(not reopened["ends"], "Unsupported beam")
    require(reopened["size"] == info["size"], "Model size")
    require(reopened["objects"] == info["objects"], "Part count")
    for field in ("count", "bottom", "center"):
        require(
            sorted(c[field] for c in reopened["components"])
            == sorted(c[field] for c in info["components"]),
            "Assembly " + field,
        )
    require(len(points) == info["vertices"], "Mesh vertices")
    require(all(math.isfinite(q) for p in points for q in p), "Invalid point")
    require(abs(min(v.z for v in points) - info["bottom"]) < 0.0001, "Ground")
    views = {}
    for name in ("primary", "secondary"):
        cam = sc.objects["Camera | " + name]
        ref = Vector(spec[name]).normalized()
        require(
            (cam.matrix_world.to_quaternion() @ Vector((0, 0, 1))).dot(ref) > 0.99999, "View direction"
        )
        require(cam.data.type == "ORTHO", "Lens")
        matrix = cam.matrix_world.inverted()
        projected = [matrix @ v for v in points]
        f = cam.data.ortho_scale
        edge = max(max(abs(v.x), abs(v.y)) for v in projected) / f
        require(0.4 < edge < 0.468, "Camera framing")
        require(all(cam.data.clip_start < -v.z < cam.data.clip_end for v in projected), "Camera clip")
        png = root / "renders" / (key + ("-side" if name == "secondary" else "") + ".png")
        with png.open("rb") as file:
            header = file.read(24)
        require(
            header[1:4] == b"PNG"
            and struct.unpack(">II", header[16:24]) == (sc.render.resolution_x, sc.render.resolution_y),
            "Render header",
        )
        views[name] = {"margin": round(0.5 - edge, 4), "sha256": digest(png)}
    require(views["primary"]["sha256"] != views["secondary"]["sha256"], "Repeated image")
    if args.library:
        # Test an actual append into an empty file, independent of the source studio.
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with bpy.data.libraries.load(str(blend), link=False, assets_only=True) as (source, target):
            require(source.collections == [spec["title"]], "Available collection")
            target.collections = [spec["title"]]
        asset = target.collections[0]
        if asset is None:
            errors.append("Append")
        else:
            bpy.context.scene.collection.children.link(asset)
            imported = list(bpy.context.scene.objects)
            require(Counter(o.get("part") for o in imported) == info["counts"], "Appended parts")
            require(all(o.active_material and o.library is None for o in imported), "Local materials")
            # Blender retains an empty library entry until the file is saved and reloaded.
            require(not any(lib.users_id for lib in bpy.data.libraries), "Linked data after append")
    return {
        "key": key,
        "sha256": digest(blend),
        "views": views,
        "handholds": len(grasps),
        "errors": errors,
    }


results = []
for spec in specs:
    if args.keys and spec["key"] not in args.keys:
        continue
    row = verify(spec)
    results.append(row)
    print("REOPEN", row["key"], row["errors"], flush=True)
if not args.keys:
    report_name = "verified-library.json" if args.library else "verified.json"
    (root / report_name).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf8")
errors = [row["key"] for row in results if row["errors"]]
if errors:
    raise RuntimeError(f"Review needed: {errors}")
print(f"Verified {len(results)} Blender files and {len(results) * 2} views.")
