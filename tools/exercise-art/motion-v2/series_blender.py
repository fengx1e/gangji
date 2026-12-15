"""Blender entry point for first-pass coverage. Geometry findings stay in the report."""

import argparse
import importlib
import json
import math
import shutil
import sys
from pathlib import Path
from time import perf_counter

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "motion-v1"), str(HERE.parent / "body-v3")]

import bpy
import checks
import numpy as np
import studio
from inputs import Handoff, read, stem
from mathutils import Vector
from qa_check import geometry
from rigging import bind
from series_input import digest, exercise, external, load_item


def create(scene, pose, body, ex, design):
    family = ex.asset_group
    if family == "reuse":
        from series_floor import adapt

        actor = adapt(scene, pose, body, ex, design)
    else:
        if family not in (
            "floor",
            "weights",
            "bells",
            "bands",
            "sling",
            "props",
            "mobility",
            "flow",
            "locomotion",
            "cardio",
            "pool",
        ):
            raise ValueError(f"Unsupported family: {family}")
        module = importlib.import_module("series_" + family)
        actor = module.create(scene, pose, body, ex, design)
    if design.get("hold"):
        from free_squats import hold

        lead = int(design["hold"])
        if not 7 <= lead <= 37:
            raise ValueError("Hold timing outside the loop")
        start, end = design.get("range", (0.0, 1.0))
        actor.balanced = tuple(start + (end - start) * v for v in hold(lead, 89 - lead))
        actor.poses = (1, 1 + lead // 2, 45)
    actor.check_lengths = True
    drive = bind(
        scene,
        pose,
        body,
        actor.pf,
        actor.sample,
        actor.goals,
        actor.alternating,
        getattr(actor, "open_palm", False),
        actor.balanced,
    )
    return actor, drive


def compose(scene, body, design, poses, quick):
    # Find a single camera translation and focus distance covering the entire
    # trajectory. Confirm edges on encoded frames, including bevelled equipment.
    az, el = map(math.radians, design.get("view", (65, 11)))
    z = Vector(
        (math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))
    )
    rot = np.array(z.to_track_quat("Z", "Y").to_matrix())
    lens = design.get("lens", 71.0)
    if "detail" in design:
        target, distance = design["detail"]
        studio.frame_camera(scene, z, tuple(target), float(distance), lens)
        return {
            "direction": list(z),
            "target": target,
            "distance": distance,
            "lens": lens,
        }
    unit = scene.camera.data.sensor_width / lens
    slope = unit * (0.5 - design.get("margin", 21) / 360)
    sub = body.modifiers["Subdivision"]
    level = sub.levels
    sub.levels = 0
    props = [
        o
        for o in scene.objects
        if o.type == "MESH"
        and o != body
        and not o.hide_render
        and o.name != "StudioFloor"
    ]
    cloud = []
    depth = []
    poses_to_test = sorted(set(poses) | set(range(1, 91, 7))) if quick else range(1, 91)
    for frame in poses_to_test:
        scene.frame_set(frame)
        v = geometry(body)[1]
        points = [v @ rot]
        depth.append(float(np.median(points[0][:, 2])))
        for obj in props:
            if obj.hide_render or obj.get("set_wall"):
                continue
            mat = np.asarray(obj.matrix_world)
            if not np.linalg.norm(mat[:3, :3]) > 1e-7:
                continue
            pts = np.asarray(obj.bound_box)
            points.append((pts @ mat[:3, :3].T + mat[:3, 3]) @ rot)
        pts = np.vstack(points)
        cloud.append(
            (
                (pts[:, :2] + slope * pts[:, 2:]).max(axis=0),
                (pts[:, :2] - slope * pts[:, 2:]).min(axis=0),
            )
        )
    sub.levels = level
    low = np.max(np.asarray(cloud)[:, 0], axis=0)
    high = np.min(np.asarray(cloud)[:, 1], axis=0)
    offset = (low + high) * 0.5
    focus = np.median(depth)
    distance = (low - high).max() / (2 * slope) - focus
    target = rot @ np.r_[offset, focus]
    if not 0.45 < distance < 30 or not np.isfinite(target).all():
        raise ValueError("Invalid scene bounds")
    studio.frame_camera(scene, z, tuple(target), float(distance), lens)
    return {
        "direction": list(z),
        "target": target.tolist(),
        "distance": float(distance),
        "lens": lens,
    }


def render(args):
    started = perf_counter()
    key = stem(args.key)
    item = load_item(args.plan, key)
    design = item["design"]
    ex = exercise(Handoff(external(args.data)), key, item)
    out = external(args.out) / key
    out.mkdir(parents=True, exist_ok=True)
    scene, pose, body = studio.open_studio(external(args.body))
    actor, control = create(scene, pose, body, ex, design)
    poses = tuple(design.get("poses", getattr(actor, "poses", (1, 19, 38))))
    if len(poses) != 3 or not all(1 <= f <= 90 for f in poses):
        raise ValueError("Invalid sample frames")
    path = out / "qa-report.json"
    if args.sample:
        report = {"mode": "sample"}
    else:
        checks.check(scene, pose, body, control, actor, out, memoize_skin=True)
        report = read(path)
        if len(report["frames"]) != 90 or report["summary"]["loop_matrix_delta"] > 1e-6:
            raise ValueError("Missing frames or skeleton seam")
        report["mode"] = "coverage"
    camera = compose(scene, body, design, poses, args.sample)
    report.update(
        exercise=key,
        name=ex.name,
        motion=ex.motion,
        scene=ex.scene,
        batch=item["batch"],
        asset_group=ex.asset_group,
        weights=ex.weights,
        params=ex.params,
        design=design,
        poses=poses,
        source=item["source"],
        plan_sha256=digest(item),
        camera_override=camera,
        check_seconds=round(perf_counter() - started, 2),
        materials={},
        frame_sides=[],
        frame_strength=[],
    )

    def save():
        path.write_text(
            json.dumps(report, ensure_ascii=False, indent=1), encoding="utf8"
        )

    save()
    if args.check_only:
        report["mode"] = "checks"
        save()
        return
    if args.require_clean:
        if not report["passed"] or report["violations"]:
            raise ValueError(
                "Geometry exceeded the release limits. See qa-report.json."
            )
        report["mode"] = "full"
    t0 = perf_counter()
    disc = studio.eevee(scene, 0)
    if args.sample:
        scene.eevee.taa_render_samples = 8
    active = None

    def set_frame(f):
        nonlocal active
        scene.frame_set(f)
        root = pose.bone_world_head("root")
        disc.location.x, disc.location.y = root.x, root.y
        if design.get("shadow") is not None:
            disc.location.x, disc.location.y = design["shadow"]
        if getattr(actor, "no_shadow", False):
            disc.hide_render = True
        u = float(control["travel"])
        alternating = ex.params.get("limb_mode") == "alternating"
        side = design.get("side", "L" if ex.unilateral else "both")
        strength = 1.0
        if alternating:
            side = "L" if u >= 0 else "R"
            fade = min(abs(u) / 0.22, 1.0)
            strength = fade * fade * (3 - 2 * fade)
        if active != side:
            prev = body.data.materials[0]
            studio.material(body, ex, side)
            report["materials"][side] = studio.highlight_signature(body)
            if not prev.users:
                bpy.data.materials.remove(prev)
            active = side
        if alternating:
            studio.highlight_strength(body, side, strength)
        return side, strength

    def still(p, size):
        studio.render_raw(scene, p, size)
        studio.composite(p, studio.BRIGHT)

    props = [
        o for o in scene.objects if o.type == "MESH" and o != body and not o.hide_render
    ]

    def snapshot():
        # Include the contact shadow. Its centre is set after scene.frame_set,
        # so the dependency graph must be evaluated before reading transforms.
        studio.update()
        return np.asarray([o.matrix_world for o in props], dtype=np.float32)

    set_frame(1)
    initial = snapshot()
    # Different evaluation histories can shift the final subdivision by
    # floating point roundoff even when the driver and bones close exactly.
    # Only reuse the first exposure after checking the evaluated skin too.
    seam = (
        not args.sample
        and report["frames"][0]["surface_sha256"]
        != report["frames"][-1]["surface_sha256"]
    )
    if seam:
        first_surface = geometry(body)[1].copy()
    set_frame(90)
    if seam:
        surface_delta = float(
            np.linalg.norm(geometry(body)[1] - first_surface, axis=1).max()
        )
        report["surface_loop_delta_m"] = surface_delta
        if not np.isfinite(surface_delta) or surface_delta > 2e-6:
            raise ValueError(f"Skin changes at the loop seam ({surface_delta} m)")
    diff = np.abs(snapshot() - initial)
    delta = float(np.max(diff, initial=0.0))
    report["prop_loop_matrix_delta"] = delta
    if not np.isfinite(delta) or delta > 2e-5:
        index = np.unravel_index(np.argmax(diff), diff.shape)[0]
        raise ValueError(
            f"Prop changes at the loop seam: {props[index].name} ({delta})"
        )
    seen = {}
    if not args.sample:
        frames = out / "frames"
        frames.mkdir(exist_ok=True)
        for f, row in enumerate(report["frames"], 1):
            side, strength = set_frame(f)
            report["frame_sides"].append(side)
            report["frame_strength"].append(strength)
            # A stationary actor can be holding a moving rope or standing on a belt.
            transforms = initial if f in (1, 90) else snapshot()
            sig = (
                side,
                strength,
                (report["frames"][0] if f == 90 else row)["surface_sha256"] or f,
                transforms.round(5).tobytes(),
            )
            file = frames / f"{f:03d}.png"
            if sig not in seen:
                still(file, 720)
                seen[sig] = file
            else:
                shutil.copyfile(seen[sig], file)
    for name, frame in zip(("start", "middle", "end"), poses, strict=True):
        set_frame(frame)
        still(out / f"{key}-{name}.png", 360 if args.sample else 1024)
    report["render_seconds"] = round(perf_counter() - t0, 2)
    report["renders"] = len(seen)
    save()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--key", required=True)
    for name in ("data", "body", "plan", "out"):
        cli.add_argument("--" + name, type=Path, required=True)
    kind = cli.add_mutually_exclusive_group()
    for flag in ("sample", "check-only", "require-clean"):
        kind.add_argument("--" + flag, action="store_true")
    render(cli.parse_args(sys.argv[sys.argv.index("--") + 1 :]))
