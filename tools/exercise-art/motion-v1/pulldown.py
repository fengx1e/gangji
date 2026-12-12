"""Build ex_0197 from the approved packed Body V3 studio, without editing it."""

import argparse
import json
import sys
from math import cos, pi, radians, sqrt
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(HERE.parent / "body-v3")]
import build_body_v3 as v3
from hand_grip import (
    _palm_frame_in_wrist_local,
    apply_anatomical_grip,
    wrist_transform_for_handle,
)
from props import (
    BAR_R,
    BEND,
    LINE_Y,
    PAD_R,
    PAD_Y,
    PULLEY,
    SLOPE,
    TOWER,
    PropFactory,
    make_lat_pulldown_machine,
    make_pro_lat_bar,
)
from static_pose import BodyPoser, aim_object, solve_two_bone_ik

SIDES = (("L", 1), ("R", -1))
DEFAULT = {"lats": 1, "biceps": 0.5, "forearm": 0.5, "rhomboids": 0.5}
HIP = 0.555
BOTTOM = 0.991
GRIP_X = 0.315
THICK = 0.026
CREASE = 0.004
BODY = "BodyV3 · Clean Muscular MPFB"
RIG = "BodyV3 · Rig"


def travel(frame):
    t = (frame - 1) / 30
    if t < 1:
        return 0.5 - 0.5 * cos(pi * t)
    if t <= 1.25:
        return 1.0
    return 0.5 + 0.5 * cos(pi * min(1.0, (t - 1.25) / 1.5))


def update():
    bpy.context.view_layer.update()


def world_coords(body):
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    a = np.empty((len(ev.data.vertices), 3), np.float32)
    ev.data.vertices.foreach_get("co", a.ravel())
    mat = np.array(ev.matrix_world, np.float32)
    return a @ mat[:3, :3].T + mat[:3, 3]


def pose_axis(pb, axis, angle):
    at = pb.head.copy()
    pb.matrix = (
        Matrix.Translation(at)
        @ Matrix.Rotation(radians(angle), 4, axis)
        @ Matrix.Translation(-at)
        @ pb.matrix
    )
    update()


def seated(p, body):
    p.reset_pose()
    delta = Vector((0, 0, HIP)) - p.bones["upperleg01.L"].head_local
    delta.x = 0.0
    p.rig.location = delta
    update()
    ankle = 0.067
    for _ in range(2):
        for side, s in SIDES:
            p.pose_leg(side, (s * 0.152, -0.406, ankle), (s * 0.10, -1, 0.03), (s * 0.10, -1, 0))
        xyz = world_coords(body)
        ankle -= float(xyz[:, 2].min())
    x, y, z = xyz.T
    seat = z[(y > -0.21) & (y < 0.16) & (abs(x) < 0.165)].min() + 0.0008
    mask = (abs(y - PAD_Y) < PAD_R) & (z > 0.46) & (abs(x) < 0.229)
    pad = (z[mask] + np.sqrt(np.maximum(0, PAD_R**2 - (y[mask] - PAD_Y) ** 2))).max() - 0.0008
    # Only the spine, neck and shoulder girdle move above the locked pelvis.
    pose_axis(p.pose["spine05"], "X", -13)
    pose_axis(p.pose["neck01"], "X", 8)
    return float(seat), float(pad)


def shoulders(p, u):
    for name in ("neck02", "head", "clavicle.L", "clavicle.R"):
        p.pose[name].rotation_quaternion.identity()
    update()
    tuck = 4 * (1 - (2 * u - 1) ** 2)
    pose_axis(p.pose["neck02"], "X", -tuck)
    pose_axis(p.pose["head"], "X", tuck + 1.5)
    for side, s in SIDES:
        clav = p.pose["clavicle." + side]
        pose_axis(clav, "Y", s * (-10 + 13 * u))
        pose_axis(clav, "Z", s * (-4 + 9 * u))


def palm(rig, side, s, center, normal):
    axis = Vector((s, 0, -SLOPE)).normalized()
    w, rot = wrist_transform_for_handle(rig, side, center, axis, normal, BAR_R, THICK)
    return w - rot @ (_palm_frame_in_wrist_local(rig, side)[1] * CREASE), rot


def grip_offset(sign):
    return Vector((sign * GRIP_X, 0, -SLOPE * (GRIP_X - BEND)))


def top_height(p):
    shoulders(p, 0.0)
    sh = p.bone_world_head("upperarm01.L")
    w, _ = palm(p.rig, "L", 1, Vector((0, LINE_Y, 0)) + grip_offset(1), Vector((0, -1, 0)))
    length = (p.upper_arm_len + p.lower_arm_len) * 0.994
    return sh.z + sqrt(length * length - (w.x - sh.x) ** 2 - (w.y - sh.y) ** 2) - w.z


def solve(p, side, s, center, u):
    sh = p.bone_world_head("upperarm01." + side)
    axis = Vector((s, 0, -SLOPE)).normalized()
    pole = Vector((s * (0.94 - 0.36 * u), 0.39 + 0.1 * u, -0.40 - 0.65 * u))
    normal = Vector((0, -1, 0))
    for _ in range(12):
        w, rot = palm(p.rig, side, s, center, normal)
        el = solve_two_bone_ik(sh, w, p.upper_arm_len, p.lower_arm_len, pole)
        new = (axis.cross(w - el) * s).normalized()
        normal = normal.lerp(new, 0.56).normalized()
    p._orient_arm_segments(side, sh, el, w, pole, rot)
    apply_anatomical_grip(p.rig, side, BAR_R, style="pulldown")
    update()
    return sh, el, w, rot


def open_scene(args, style="cycles"):
    source = "body_v3_study.blend" if style == "cycles" else "body_v3_eevee.blend"
    bpy.ops.wm.open_mainfile(filepath=str(args.source / source), load_ui=False)
    scene = bpy.context.scene
    rig, body = bpy.data.objects[RIG], bpy.data.objects[BODY]
    body.modifiers["Armature"].use_deform_preserve_volume = True
    maps = {img.name: img for img in bpy.data.images}
    maps.update(lines=maps["v3_lines_2k"], side_cov=maps["v3_side_cov_2k"])
    weights = v3.load_exercise_weights(args.regions, "ex_0197") if args.regions else DEFAULT
    if weights != DEFAULT:
        raise ValueError(f"Unexpected ex_0197 weights {weights}")
    v3.assign_material(
        body, v3.make_v3_two_tier_material("0197 · " + style, maps, weights, cel_shaded=style == "eevee")
    )
    return scene, BodyPoser(rig), body


def options():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--regions", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--mode", choices=("quick", "qa"), default="qa")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.out.mkdir(exist_ok=True, parents=True)
    return args


def drive(obj, prop, axis, control, expr="u", table=None):
    """A response curve sampled in travel space, never a second time channel."""
    fc = obj.driver_add(prop, axis) if axis is not None else obj.driver_add(prop)
    for modifier in list(fc.modifiers):
        fc.modifiers.remove(modifier)
    d = fc.driver
    d.type = "SCRIPTED"
    var = d.variables.new()
    var.name = "u"
    var.targets[0].id = control
    var.targets[0].data_path = '["travel"]'
    d.expression = expr
    if table:
        # Blender coalesces very close key times. Keep the densely sampled
        # end ranges distinct by expanding only the response curve domain.
        d.expression = "10000*u"
        fc.keyframe_points.add(len(table))
        for key, (u, value) in zip(fc.keyframe_points, table):
            key.co = (10000 * u, value)
            key.interpolation = "LINEAR"
        fc.update()


def machine(scene, pf, p, body):
    seat, pad = seated(p, body)
    top = top_height(p)
    mover, near, far = make_lat_pulldown_machine(pf, seat, pad)
    bar = make_pro_lat_bar(pf)
    control = pf.empty("0197 · Stroke")
    control["travel"] = 0.0
    control.id_properties_ui("travel").update(min=0, max=1)
    control["top"] = top
    control["bottom"] = BOTTOM
    control["pad"] = pad
    control["seat"] = seat
    start = mover.location.z
    control["stack_start"] = start
    stroke = top - BOTTOM
    bar.location = (0, LINE_Y, top)
    drive(bar, "location", 2, control, f"{top}-{stroke}*u")
    drive(mover, "location", 2, control, f"{start}+{stroke}*u")
    for cable, y, offset, d in ((near, LINE_Y, top + 0.077, -stroke), (far, TOWER, start + 0.428, stroke)):
        cable.location.y = y
        drive(cable, "location", 2, control, f"{(PULLEY + offset) / 2}+({d / 2})*u")
        drive(cable, "scale", 2, control, f"{PULLEY - offset}-({d})*u")
    wrists = {}
    for side, s in SIDES:
        grip = pf.empty("Grip." + side, grip_offset(s), parent=bar)
        ik = pf.empty("Hand IK." + side)
        c = ik.constraints.new("CHILD_OF")
        c.target = grip
        c.inverse_matrix = Matrix.Identity(4)
        wrists[side] = ik
    # Constant world targets lock the planted limbs, even when the driver changes.
    for name in ("root", "upperleg01.L", "upperleg01.R", "foot.L", "foot.R"):
        pb = p.pose[name]
        target = pf.empty("Contact." + name)
        target.matrix_world = p.rig.matrix_world @ pb.matrix
        update()
        c = pb.constraints.new("COPY_TRANSFORMS")
        c.target = target
        c.name = "Seat" if name == "root" else ("Floor" if name.startswith("foot") else "Thigh restraint")
    update()
    return control, wrists


def constraints(p):
    # MPFB local axes are not anatomical zero (notably a flexed rest elbow).
    # These Euler envelopes are in the rig's *local rest basis*, in degrees.
    bounds = {
        "upperarm01": ((-92, 115), (-85, 85), (-145, 145)),
        "lowerarm01": ((-53, 105), (-46, 46), (-45, 45)),
        "wrist": ((-65, 68), (-40, 40), (-35, 35)),
        "upperleg01": ((-120, 36), (-45, 45), (-48, 48)),
        "lowerleg01": ((-17, 132), (-22, 22), (-18, 18)),
        "foot": ((-42, 52), (-28, 28), (-24, 24)),
    }
    for side, s in SIDES:
        for prefix, axes in bounds.items():
            pb = p.pose[prefix + "." + side]
            c = pb.constraints.new("LIMIT_ROTATION")
            c.owner_space = "LOCAL"
            c.euler_order = "XYZ"
            for axis, (lo, hi) in zip("xyz", axes):
                setattr(c, "use_limit_" + axis, True)
                setattr(c, "min_" + axis, radians(lo))
                setattr(c, "max_" + axis, radians(hi))
    update()


def bind(scene, p, control, wrists, count, body):
    from corrective import add_elbow_keys, elbow_delta

    knots = (0.16, 0.24, 0.32, 0.40, 0.5, 0.62, 0.75, 0.87, 0.94, 1.0)
    corrections = {}
    for key in ("Hide helpers", "Subdivision"):
        body.modifiers[key].show_viewport = False
    channels = {}

    def sample(obj, prop, value):
        data = channels.setdefault((obj, prop), [])
        if prop == "rotation_quaternion" and data and value.dot(data[-1][1]) < 0:
            value.negate()
        data.append((u, value.copy()))

    upper = ["clavicle", "upperarm01", "upperarm02", "lowerarm01", "lowerarm02"]
    # Include every output sample in the travel table. Work near lockout needs
    # denser knots because elbow flexion is nonlinear in shoulder-wrist distance.
    values = sorted({travel(f) for f in range(1, 91)} | {0.0, 0.5, 1.0}) if count == 90 else [0.0, 0.5, 1.0]
    values = sorted(set(values) | set(knots))
    for u in values:
        control["travel"] = u
        control.update_tag()
        update()
        shoulders(p, u)
        for name in ("neck02", "head"):
            pb = p.pose[name]
            sample(pb, "rotation_quaternion", pb.rotation_quaternion)
        for side, s in SIDES:
            ik = wrists[side]
            center = ik.matrix_world.translation.copy()
            _sh, _el, w, rot = solve(p, side, s, center, u)
            sample(ik, "location", w - center)
            sample(ik, "rotation_quaternion", rot.to_quaternion())
            for prefix in upper:
                pb = p.pose[prefix + "." + side]
                sample(pb, "location", pb.location)
                sample(pb, "rotation_quaternion", pb.rotation_quaternion)
        if u in knots:
            corrections[u] = elbow_delta(body, p)
    for key in ("Hide helpers", "Subdivision"):
        body.modifiers[key].show_viewport = True
    add_elbow_keys(body, control, corrections, drive)
    for (obj, prop), values in channels.items():
        if prop == "rotation_quaternion":
            obj.rotation_mode = "QUATERNION"
        for k in range(len(values[0][1])):
            table = [(u, value[k]) for u, value in values]
            if max(v for u, v in table) - min(v for u, v in table) > 1e-8:
                drive(obj, prop, k, control, table=table)
            else:
                getattr(obj, prop)[k] = table[0][1]
    for side, s in SIDES:
        wrist = p.pose["wrist." + side]
        c = wrist.constraints.new("COPY_TRANSFORMS")
        c.target = wrists[side]
        c.name = "Analytic IK · grip"
    constraints(p)
    scene.frame_start, scene.frame_end = 1, 90
    scene.render.fps = 30
    scene.render.fps_base = 1
    for f in list(range(1, 91)) + [38.5, 83.5]:
        control["travel"] = travel(f)
        control.keyframe_insert(data_path='["travel"]', frame=f)
    for key in control.animation_data.action.fcurves[0].keyframe_points:
        key.interpolation = "LINEAR"
    scene.frame_set(1)
    update()


def setup(args, style="cycles"):
    scene, p, body = open_scene(args, style)
    if style == "cycles":
        v3.configure_cycles_gpu(scene, 32)
    scene.render.use_persistent_data = True
    bpy.context.preferences.filepaths.save_version = 0
    pf = PropFactory(scene)
    control, wrists = machine(scene, pf, p, body)
    bind(scene, p, control, wrists, 3 if args.mode == "quick" else 90, body)
    for o in scene.objects:
        if o.type == "EMPTY":
            o.empty_display_size = 0.035
        if (
            o.type == "MESH"
            and o != body
            and o.name not in ("StudioFloor", "EeveeContactShadow")
            and o.name not in bpy.data.collections["BodyCol"].objects
        ):
            bpy.data.collections["BodyCol"].objects.link(o)
    return scene, p, body, control


def camera(scene, view):
    loc = (3.98, 4.50, 1.08) if view == "main" else (6.18, -0.39, 1.08)
    target = (0, -0.39, 1.09)
    scene.camera.data.lens = 87.0
    aim_object(scene.camera, loc, target)
    update()


def still(scene, path, view, size, samples):
    camera(scene, view)
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.cycles.samples = samples
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    v3.composite_png_exact_srgb(path)


def main(args):
    scene, p, body, control = setup(args)
    from qa_check import run_exercise_qa

    if not run_exercise_qa(scene, p.rig, body, control, args.out, args.mode == "quick"):
        raise RuntimeError("QA failed")
    if args.mode == "qa":
        import hashlib

        scene.frame_set(1)
        camera(scene, "main")
        scene.render.filepath = "//ex_0197/frames/"
        v3.prepare_study(scene, body)
        project = args.out / "ex_0197.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(project))
        report = args.out / "qa-report.json"
        result = json.loads(report.read_text(encoding="utf8"))
        result["blend_sha256"] = hashlib.sha256(project.read_bytes()).hexdigest()
        result["weights"] = DEFAULT
        report.write_text(json.dumps(result, indent=2), encoding="utf8")


if __name__ == "__main__":
    main(options())
