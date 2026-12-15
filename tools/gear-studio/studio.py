"""Create editable Blender scenes with two cameras, studio illumination and offline renders."""

import json

import bpy
from check import bounds, inspect_parts
from clearance import clearance
from geometry import _created, group, material, unit
from grips import inspect_grips
from mathutils import Vector as V
from sightlines import candidates, visible


def configure(samples, resolution, cpu):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 5
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.file_format = "PNG"
    scene.render.use_persistent_data = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 8
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -1.27
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.unit_settings.system = "METRIC"
    if not cpu:
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "OPTIX"
            prefs.get_devices()
            if any(d.type == "OPTIX" for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == "OPTIX"
                scene.cycles.device = "GPU"
        except (TypeError, AttributeError, RuntimeError):
            scene.cycles.device = "CPU"
    return scene


def camera(name, points, direction, light_scale):
    rotation = (-unit(direction)).to_track_quat("-Z", "Y")
    inverse = rotation.inverted()
    lo, hi = bounds([inverse @ p for p in points])
    center = rotation @ ((lo + hi) * 0.5)
    scale = max((hi - lo)[:2]) * 1.135
    bpy.ops.object.camera_add(location=center + unit(direction) * 7 * light_scale)
    cam = bpy.context.object
    cam.name = name
    cam.rotation_euler = rotation.to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale
    cam.data.clip_start = 0.001
    cam.data.clip_end = max(200, light_scale * 30)
    return cam


def lighting(scene, center, k, floor_level):
    world = scene.world or bpy.data.worlds.new("Studio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.975, 0.985, 1, 1)
    bg.inputs["Strength"].default_value = 0.51

    def area(pos, power, w, h, color, name):
        bpy.ops.object.light_add(type="AREA", location=center + V(pos) * k)
        l = bpy.context.object
        l.name = name
        l.data.energy = power * k * k
        l.data.color = color
        l.data.shape = "RECTANGLE"
        l.data.size = w * k
        l.data.size_y = h * k
        l.rotation_euler = (center - l.location).to_track_quat("-Z", "Y").to_euler()

    area((-2.1, -2.9, 3.9), 500, 2.6, 1.5, (1, 0.954, 0.91), "Key")
    area((1.2, 2, 3.1), 425, 3.2, 0.65, (0.80, 0.88, 1), "Strip | edge")
    area((3.5, -1, 2.4), 255, 1.5, 3, (1, 1, 1), "Fill")
    area((-3.1, 2.1, 3.2), 420, 2.9, 2.6, (0.94, 0.965, 1), "Rim")
    floor = material("Studio floor", (1, 1, 1), 0, 0.82, 0, 0.37)
    bpy.ops.mesh.primitive_plane_add(size=100 * k, location=(0, 0, floor_level))
    ground = bpy.context.object
    ground.name = "Studio floor"
    ground.data.materials.append(floor)
    ground.hide_select = True
    ground.hide_set(True)


def make(spec, fn, args):
    scene = configure(args.samples, args.size, args.cpu)
    key = spec["key"]
    scene.name = spec["title"] + " | " + key
    scene["reference"] = spec["reference"]
    scene["inspection"] = spec["check"]
    if spec.get("supportReference"):
        scene["support_reference"] = spec["supportReference"]
    scene["inventory_status"] = "reserve" if spec.get("parked") else "active"
    with group("01 | " + spec["title"]):
        fn()
    bpy.context.view_layer.update()
    points, info = inspect_parts(_created, bpy.context.evaluated_depsgraph_get())
    info.update(key=key, primary=spec["primary"], secondary=spec["secondary"])
    info["components_expected"] = spec.get("pieces", 1)
    info["counts"] = {
        n: sum(o["part"] == n for o in _created) for n in sorted({o["part"] for o in _created})
    }
    info["issues"] = clearance(_created, bpy.context.evaluated_depsgraph_get())
    info["grips"] = inspect_grips(_created, bpy.context.evaluated_depsgraph_get())
    views = [spec["primary"], spec["secondary"]]
    if args.angles and not spec.get("suspended") and spec["key"] != "pool":
        views += candidates()
    scores = visible(_created, bpy.context.evaluated_depsgraph_get(), info["grips"], views)
    info["visibility"] = scores[:2]
    if len(info["grips"]) != spec["handholds"]:
        info["issues"].append("Handhold count")
    for g, a, b in zip(info["grips"], *info["visibility"]):
        if max(a, b) < 0.6:
            info["issues"].append(g["name"] + " obscured in both views")
    if args.angles:
        folder = args.out / "angles"
        folder.mkdir(exist_ok=True)
        (folder / (key + ".json")).write_text(json.dumps(list(zip(views, scores))), encoding="utf8")
    for grasp in info["grips"]:
        if grasp["obstacles"]:
            info["issues"].append(grasp["name"] + " / " + ", ".join(grasp["obstacles"]))
    for name in spec.get("exclude", []):
        if name in info["counts"]:
            info["issues"].append("Unexpected " + name)

    if len(info["components"]) != info["components_expected"]:
        info["issues"].append("component count")
    if not spec.get("suspended", False) and any(abs(c["bottom"]) > 0.003 for c in info["components"]):
        info["issues"].append("floor contact")
    for name, count in spec.get("require", {}).items():
        if info["counts"].get(name, 0) != count:
            info["issues"].append(name + " count")
    if min(info["size"]) <= 0:
        raise ValueError("Flat object")
    if spec.get("type") == "plate" and not info["counts"].get("Loading sleeve"):
        info["issues"].append("plate receiver")
    if spec.get("type") == "pin" and not info["counts"].get("Selector pin"):
        info["issues"].append("weight pin")
    root = args.out
    (root / "audit" / (key + ".json")).write_text(
        json.dumps(info, ensure_ascii=False, indent=2), encoding="utf8"
    )
    print(
        "AUDIT", key, info["objects"], len(info["components"]), info["bottom"], info["issues"], flush=True
    )
    if args.audit:
        return
    if (info["issues"] or info["ends"]) and not args.draft:
        raise RuntimeError(f"Geometry requires review for {key}: {info['issues']} {info['ends']}")
    k = max(0.18, max(info["size"]) * 0.59)
    lo, hi = bounds(points)
    center = (lo + hi) * 0.5
    cameras = [camera("Camera | " + name, points, spec[name], k) for name in ("primary", "secondary")]
    lighting(scene, center, k, lo.z - (0.15 * k if spec.get("suspended") else 0))
    scene.camera = cameras[0]
    for obj in list(scene.objects):
        if obj.type in ("LIGHT", "CAMERA"):
            obj.hide_set(True)
    bpy.ops.object.select_all(action="DESELECT")
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.region_3d.view_location = center
                space.region_3d.view_distance = k * 2
                space.region_3d.view_perspective = "CAMERA"
                space.shading.color_type = "MATERIAL"
                space.shading.show_cavity = True
                space.clip_end = max(k * 40, 100)
    if not args.draft:
        scene.render.filepath = "//" + key + ".png"
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(root / "models" / (key + ".blend")), compress=True)
    for i, cam in enumerate(cameras):
        scene.camera = cam
        dest = root / ("draft" if args.draft else "renders")
        scene.render.filepath = str(dest / (key + ("-side" if i else "") + ".png"))
        bpy.ops.render.render(write_still=True)
