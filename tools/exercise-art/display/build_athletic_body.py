"""Build a lean athletic male body with clean forearms/wrists, real 3D compression shorts,
and 2K Cycles-baked anatomical normal, inter-muscle crease, fiber striation, and 17-muscle
region masks aligned with Diego Lujan Garcia's ecorche (CC BY 4.0) over the CC0 MPFB rig.

Usage:
    blender -b tools/exercise-art/display/ex_0025-display.blend --python-exit-code 1 \
        --python tools/exercise-art/display/build_athletic_body.py -- \
        --diego "D:/Documents/ChatGPT/.codex/exercise-art-toolchain/diego-ecorche-python.glb" \
        --save "tools/exercise-art/display/ex_0025-display.blend" \
        --preview "D:/Documents/ChatGPT/exercise-art-preview/antigravity-v1"
"""

import argparse
from collections import defaultdict
from math import acos, atan2, cos, exp, radians, sin, sqrt
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build_bench import BODY_TO_WORLD, WORLD_TO_BODY, hand_rotation, place_bone, place_segment, solve_joint  # noqa: E402
from render import MUSCLES, catalog_weights  # noqa: E402


BODY_OBJ = "C • Continuous skin with sculpted muscle definition"
BASE_OBJ = "B • skin envelope over Diego"
RIG_OBJ = "Mannequin · rig"
BAR_OBJ = "Barbell · motion control"
SHORTS_OBJ = "Athletic wear · compression shorts"
ATLAS_OBJ = "Whole-body model · neutral stance"
ATLAS_SHORTS_OBJ = "Whole-body model · compression shorts"
SKIN_MAT = "Matte gray skin / catalog muscle weights"
ATLAS_MAT = "Whole-body material · charcoal gray"

WORLD_ROT = BODY_TO_WORLD.to_3x3()
BODY_ROT = WORLD_TO_BODY.to_3x3()

# Deep, rich anatomical red/coral palette aligned with original asset pack & Hevy under AgX
PALETTE = {
    0.5: (0.55, 0.135, 0.062, 1.0),
    0.75: (0.45, 0.052, 0.020, 1.0),
    1: (0.36, 0.016, 0.007, 1.0),
}

ATLAS_HEX = (
    "#d44b3e", "#e59228", "#dc5c91", "#dda02e", "#2d87aa", "#9b6bc7",
    "#b8dc4f", "#436cc9", "#df5339", "#55a44e", "#9c59b0", "#6c8456",
    "#f25c46", "#31a091", "#b57e54", "#48b7c2", "#5f5675",
)


def smooth(lo, hi, val):
    t = min(1.0, max(0.0, (val - lo) / (hi - lo)))
    return t * t * (3.0 - 2.0 * t)


def window(val, a, b, c, d):
    return smooth(a, b, val) * (1.0 - smooth(c, d, val))


def gauss(val, center, spread):
    return exp(-((val - center) / spread) ** 2)


def along(p, a, b):
    d = b - a
    t = (p - a).dot(d) / d.length_squared
    return t, p - a - d * t


def configure_cycles_gpu(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    scene.cycles.device = "CPU"
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
        except (TypeError, RuntimeError):
            continue
        if any(dev.type == backend for dev in prefs.devices):
            for dev in prefs.devices:
                dev.use = dev.type == backend
            scene.cycles.device = "GPU"
            break


def rest_joints(rig):
    def head(name):
        return rig.data.bones[name].head_local.copy()

    return {
        side: [
            head(f"upperarm01.{side}"),
            head(f"lowerarm01.{side}"),
            head(f"wrist.{side}"),
            head(f"upperleg01.{side}"),
            head(f"lowerleg01.{side}"),
            head(f"foot.{side}"),
        ]
        for side in ("L", "R")
    }


def athletic_macro_offset(p, normal, joints):
    """Smooth, outward-safe muscular athletic shaping aligned with Gym Visual / Hevy proportions:
    stronger and fuller than slim mannequin, far cleaner and less bulky than land4land.
    Never pinches wrists, elbows, knees, ankles, hands, feet, or head.
    """
    x, y, z = p
    ax = abs(x)
    side = 1.0 if x >= 0.0 else -1.0
    shoulder, elbow, wrist, hip, knee, ankle = joints["L" if x >= 0.0 else "R"]

    u_arm, rad_arm = along(p, shoulder, elbow)
    u_fore, rad_fore = along(p, elbow, wrist)
    u_thigh, rad_thigh = along(p, hip, knee)
    u_calf, rad_calf = along(p, knee, ankle)

    head_fade = 1.0 - smooth(1.445, 1.505, z)
    foot_fade = smooth(0.110, 0.180, z)
    torso_gate = (1.0 - smooth(0.175, 0.235, ax)) * head_fade * smooth(0.84, 0.92, z)

    shift = Vector((0.0, 0.0, 0.0))

    # --- 1. Torso: strong athletic chest, solid muscular core, broad V-taper lats & traps ---
    front = smooth(-0.015, -0.095, y) * smooth(0.08, 0.62, -normal.y)
    back = smooth(0.015, 0.075, y) * smooth(0.08, 0.62, normal.y)

    # Full, square athletic pectoralis major shelf
    pec_x = gauss(ax, 0.098, 0.072) * smooth(0.008, 0.030, ax)
    pec_z = gauss(z, 1.322, 0.058)
    pec_shelf = pec_x * pec_z * front * torso_gate
    shift.y -= 0.0165 * pec_shelf
    shift.z += 0.0028 * pec_shelf

    # Defined 6-pack rectus abdominis + oblique athletic thickness
    abs_zone = window(z, 1.005, 1.055, 1.240, 1.272) * gauss(ax, 0.042, 0.044) * smooth(0.006, 0.020, ax) * front
    abs_pads = sum(gauss(z, cz, 0.022) for cz in (1.206, 1.150, 1.092))
    shift.y -= 0.0060 * abs_zone * abs_pads

    # Athletic oblique / core thickness (avoid pinched hourglass waist!)
    core_side = window(z, 0.985, 1.045, 1.220, 1.285) * smooth(0.095, 0.140, ax) * torso_gate
    shift.x += side * 0.0032 * core_side
    shift.y -= 0.0025 * core_side * front

    # Broad athletic lat flare (V-taper upper back)
    lat_zone = window(z, 1.115, 1.190, 1.335, 1.395) * smooth(0.070, 0.145, ax) * torso_gate
    shift.x += side * 0.0115 * lat_zone * (0.45 + 0.55 * back)
    shift.y += 0.0105 * lat_zone * back

    # Muscular trapezius & upper back
    trap_zone = window(z, 1.310, 1.365, 1.465, 1.510) * gauss(ax, 0.078, 0.058) * back
    shift.y += 0.0095 * trap_zone
    shift.z += 0.0060 * trap_zone * smooth(0.032, 0.085, ax)

    # Erector spinae / lower back fullness
    erector_zone = window(z, 1.010, 1.065, 1.220, 1.275) * gauss(ax, 0.040, 0.030) * back
    shift.y += 0.0062 * erector_zone

    # --- 2. Shoulders (Deltoid caps): strong, rounded, athletic ---
    if rad_arm.length > 1e-5:
        adir = rad_arm.normalized()
        lat_a = max(0.0, side * adir.x)
        ant_a = max(0.0, -adir.y)
        post_a = max(0.0, adir.y)
        delt_gate = gauss(u_arm, 0.04, 0.25) * smooth(0.140, 0.195, ax) * (1.0 - smooth(1.440, 1.490, z))
        delt_vol = 0.0150 * delt_gate * (0.76 * lat_a + 0.56 * ant_a + 0.56 * post_a)
        shift += adir * delt_vol
        shift.x += side * 0.0065 * delt_gate * lat_a

        # Upper arm: fuller athletic bicep peak + horseshoe tricep
        upper_zone = window(u_arm, 0.16, 0.32, 0.80, 0.97) * smooth(0.185, 0.235, ax)
        bicep_vol = 0.0105 * upper_zone * gauss(u_arm, 0.54, 0.25) * (ant_a ** 1.25)
        tricep_vol = 0.0125 * upper_zone * gauss(u_arm, 0.48, 0.27) * (0.70 * post_a + 0.48 * lat_a)
        shift += adir * (bicep_vol + tricep_vol)

    # --- 3. Forearms & Wrists (Strong athletic upper forearm, solid natural wrist!) ---
    if rad_fore.length > 1e-5:
        fdir = rad_fore.normalized()
        fore_rad_gate = 1.0 - smooth(0.068, 0.098, rad_fore.length)
        fore_valid = window(u_fore, -0.05, 0.08, 0.96, 1.06) * fore_rad_gate * smooth(0.28, 0.34, ax)
        upper_fore = window(u_fore, 0.02, 0.16, 0.56, 0.80) * fore_rad_gate * smooth(0.28, 0.34, ax)
        fore_lat = max(0.0, side * fdir.x)
        fore_ant = max(0.0, -fdir.y)
        fore_post = max(0.0, fdir.y)
        fore_belly = 0.0080 * upper_fore * gauss(u_fore, 0.30, 0.27) * (0.68 + 0.35 * fore_lat + 0.20 * fore_ant + 0.15 * fore_post)
        wrist_zone = window(u_fore, 0.62, 0.78, 0.96, 1.05) * fore_rad_gate * smooth(0.36, 0.42, ax)
        wrist_support = 0.0026 * wrist_zone
        shift += fdir * (fore_belly + wrist_support) * (1.0 if fore_valid > 0.0 else 0.0)

    # --- 4. Lower Body: strong athletic quads, glutes, hamstrings, calves ---
    if rad_thigh.length > 1e-5:
        tdir = rad_thigh.normalized()
        t_lat = max(0.0, side * tdir.x)
        t_med = max(0.0, -side * tdir.x)
        t_ant = max(0.0, -tdir.y)
        t_post = max(0.0, tdir.y)
        thigh_gate = window(u_thigh, 0.05, 0.18, 0.80, 0.94) * (1.0 - smooth(0.12, 0.17, rad_thigh.length))
        quad_outer = 0.0115 * thigh_gate * gauss(u_thigh, 0.45, 0.29) * (t_lat ** 1.15)
        quad_front = 0.0100 * thigh_gate * gauss(u_thigh, 0.46, 0.29) * (t_ant ** 1.35)
        quad_teardrop = 0.0092 * thigh_gate * gauss(u_thigh, 0.72, 0.17) * (t_med * 0.7 + t_ant * 0.6)
        ham_vol = 0.0085 * thigh_gate * gauss(u_thigh, 0.46, 0.29) * (t_post ** 1.25)
        shift += tdir * (quad_outer + quad_front + quad_teardrop + ham_vol)

    glute_zone = window(z, 0.79, 0.85, 0.96, 1.02) * gauss(ax, 0.094, 0.064) * back
    shift.y += 0.0085 * glute_zone

    if rad_calf.length > 1e-5:
        cdir = rad_calf.normalized()
        c_post = max(0.0, cdir.y)
        c_lat = max(0.0, side * cdir.x)
        c_med = max(0.0, -side * cdir.x)
        calf_gate = window(u_calf, 0.08, 0.20, 0.62, 0.78) * foot_fade * (1.0 - smooth(0.085, 0.125, rad_calf.length))
        calf_vol = 0.0095 * calf_gate * gauss(u_calf, 0.34, 0.21) * (0.78 * c_post + 0.30 * c_lat + 0.32 * c_med)
        shift += cdir * calf_vol

    return shift


def compute_detail_mask(p, joints):
    """1.0 on body muscles, smoothly 0.0 on head/face, distal wrists/hands, and ankles/feet."""
    x, y, z = p
    ax = abs(x)
    shoulder, elbow, wrist, hip, knee, ankle = joints["L" if x >= 0.0 else "R"]
    u_fore, rad_fore = along(p, elbow, wrist)

    # Keep head/face clean smooth skin and soften upper neck just below jawline
    head_ok = 1.0 - smooth(1.425, 1.495, z)
    # Keep ankles/feet clean smooth skin (no vertical tendon streaks above ankle)
    foot_ok = smooth(0.125, 0.205, z)
    # Let forearm muscles taper gracefully down toward the wrist, clean smooth wrist & hand
    wrist_ok = 1.0
    if ax > 0.28 and rad_fore.length < 0.090 and u_fore > 0.56:
        wrist_ok = 1.0 - smooth(0.64, 0.86, u_fore)
    if ax > 0.44 and (p - wrist).length < 0.16 and u_fore > 0.88:
        wrist_ok = 0.0
    return float(head_ok * foot_ok * wrist_ok)


def copy_vertex_weights(dst_obj, src_obj):
    """Restore clean un-hacked MPFB deform weights from BASE_OBJ onto BODY_OBJ."""
    dst_obj.vertex_groups.clear()
    idx_map = {}
    for g in src_obj.vertex_groups:
        ng = dst_obj.vertex_groups.new(name=g.name)
        idx_map[g.index] = ng
    for v in src_obj.data.vertices:
        vi = v.index
        for elem in v.groups:
            if elem.weight > 1e-6:
                idx_map[elem.group].add([vi], elem.weight, "REPLACE")


def shape_athletic_body(skin, base, rig, joints):
    """Reset BODY_OBJ from clean BASE_OBJ and apply lean athletic macro proportions."""
    if len(skin.data.vertices) != len(base.data.vertices):
        raise ValueError("Base and body mesh vertex counts do not match")

    # Restore clean un-mangled weights & arm volume preservation
    copy_vertex_weights(skin, base)
    for mod in skin.modifiers:
        if mod.type == "ARMATURE":
            mod.use_deform_preserve_volume = True

    base_coords = np.empty(len(base.data.vertices) * 3, dtype=np.float32)
    base.data.vertices.foreach_get("co", base_coords)
    base_pts = base_coords.reshape(-1, 3)

    # Compute vertex normals from clean base mesh
    base_norms = np.empty_like(base_pts)
    for i, v in enumerate(base.data.vertices):
        base_norms[i] = v.normal

    new_pts = np.empty_like(base_pts)
    contract_pts = np.empty_like(base_pts)
    detail_mask = np.empty(len(base_pts), dtype=np.float32)

    for i in range(len(base_pts)):
        p = Vector(base_pts[i])
        n = Vector(base_norms[i])
        off = athletic_macro_offset(p, n, joints)
        q = p + off
        new_pts[i] = q

        # Subtle dynamic contraction during bench press (chest + front delt + triceps)
        ax = abs(p.x)
        chest_pump = gauss(ax, 0.095, 0.075) * gauss(p.z, 1.32, 0.06) * smooth(-0.03, -0.10, p.y)
        arm_pump = smooth(0.18, 0.25, ax) * gauss(p.z, 1.24, 0.14) * (1.0 - smooth(0.36, 0.42, ax))
        c_off = Vector((0.0, -0.0040 * chest_pump, 0.0012 * chest_pump)) + n * (0.0022 * arm_pump)
        contract_pts[i] = q + c_off

        detail_mask[i] = compute_detail_mask(q, joints)

    # Apply to Basis ("Rest muscle volume") and "Press contraction" shape keys cleanly
    mesh = skin.data
    flat_new = np.ascontiguousarray(new_pts.ravel(), dtype=np.float32)
    flat_con = np.ascontiguousarray(contract_pts.ravel(), dtype=np.float32)

    if mesh.shape_keys and len(mesh.shape_keys.key_blocks) >= 2:
        mesh.shape_keys.key_blocks[0].data.foreach_set("co", flat_new)
        mesh.shape_keys.key_blocks[1].data.foreach_set("co", flat_con)
    mesh.vertices.foreach_set("co", flat_new)
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.update()

    # Store smooth Detail mask and Arm gate attributes for shader (prevents arm-to-ribcage bleed)
    attr = mesh.attributes.get("Detail mask") or mesh.attributes.new("Detail mask", "FLOAT", "POINT")
    attr.data.foreach_set("value", detail_mask)
    arm_gate_vals = np.asarray([smooth(0.172, 0.205, abs(float(p[0]))) for p in new_pts], dtype=np.float32)
    ag_attr = mesh.attributes.get("Arm gate") or mesh.attributes.new("Arm gate", "FLOAT", "POINT")
    ag_attr.data.foreach_set("value", arm_gate_vals)


def remove_separate_shorts():
    """Remove any legacy separate 3D shorts objects; shorts are now painted directly onto the body via 2K UV mask."""
    for name in (SHORTS_OBJ, ATLAS_SHORTS_OBJ):
        old = bpy.data.objects.get(name)
        if old is not None:
            bpy.data.objects.remove(old, do_unlink=True)


# --- Tight Closed Barbell Grip Solver (all 4 fingers + opposable thumb firmly wrapped around 31mm bar) ---

TIGHT_DIGIT_RADII = {
    2: (0.0248, 0.0222, 0.0208),
    3: (0.0252, 0.0226, 0.0208),
    4: (0.0248, 0.0222, 0.0205),
    5: (0.0236, 0.0215, 0.0205),
}


def _local_goal(bone, matrices):
    parent = bone.parent
    return matrices[parent.name] @ parent.bone.matrix_local.inverted() @ bone.bone.matrix_local


def _steer_bone(bone, start, end, matrices):
    transform = _local_goal(bone, matrices)
    old = transform.to_3x3() @ Vector((0.0, 1.0, 0.0))
    new = BODY_ROT @ (end - start).normalized()
    rotation = old.rotation_difference(new).to_matrix()
    transform = (rotation @ transform.to_3x3()).to_4x4()
    transform.translation = WORLD_TO_BODY @ start
    place_bone(bone, transform, matrices)


def _segment_clearance(a, b):
    delta = b - a
    t = max(0.0, min(1.0, -a.dot(delta) / max(1e-10, delta.length_squared)))
    return (a + delta * t).length


def _curl_tight(start, shaft, length, width_delta, desired_radius, padding):
    cross = Vector((start.y - shaft.y, start.z - shaft.z))
    radial = max(cross.length, 1e-5)
    theta = atan2(cross.y, cross.x)
    length_cross = sqrt(max(1e-8, length * length - width_delta * width_delta))
    radius = max(abs(radial - length_cross) + 0.0003, desired_radius)
    for _ in range(18):
        ratio = (radial * radial + radius * radius - length_cross * length_cross) / (2.0 * radial * radius)
        angle = theta + acos(max(-1.0, min(1.0, ratio)))
        end = Vector((radius * cos(angle), radius * sin(angle)))
        if _segment_clearance(cross, end) >= 0.0155 + padding:
            break
        radius += 0.0012
    return Vector((start.x + width_delta, shaft.y + end.x, shaft.z + end.y))


def _tight_thumb_chain(root, shaft, sign, lengths, index_mid, index_tip):
    """Wrap thumb cleanly around front-bottom of barbell resting outside index/middle fingertips (zero self-clipping)."""
    target = Vector((index_tip.x + sign * 0.002, shaft.y - 0.0305, shaft.z - 0.0135))
    p1 = Vector((root.x - sign * 0.004, shaft.y - 0.008, shaft.z - 0.028))
    p2 = Vector((index_mid.x - sign * 0.010, shaft.y - 0.028, shaft.z - 0.022))
    points = [root.copy(), p1, p2, target.copy()]
    for _ in range(16):
        points[-1] = target.copy()
        for i in (2, 1, 0):
            d = points[i] - points[i + 1]
            if d.length > 1e-6:
                points[i] = points[i + 1] + d.normalized() * lengths[i]
        points[0] = root.copy()
        for i in (0, 1, 2):
            d = points[i + 1] - points[i]
            if d.length > 1e-6:
                points[i + 1] = points[i] + d.normalized() * lengths[i]
        for k in (1, 2):
            yz = Vector((points[k].y - shaft.y, points[k].z - shaft.z))
            if yz.length < 0.0245:
                yz = yz.normalized() * 0.0245 if yz.length > 1e-5 else Vector((-0.0245, -0.012))
                points[k].y = shaft.y + yz.x
                points[k].z = shaft.z + yz.y
    return points


def tighten_bench_grip(bench_scene, rig):
    """Re-solve hand/wrist/finger/thumb keyframes across all 37 frames so both hands grip the barbell
    in a tight, natural closed full grip with healthy ~172-174 deg lockout reach.
    """
    bar = bpy.data.objects[BAR_OBJ]
    grips = {"L": 1.0, "R": -1.0}
    sh_l, el_l, wr_l = [rig.data.bones[f"{name}.L"].head_local.copy() for name in ("upperarm01", "lowerarm01", "wrist")]
    upper_len = (el_l - sh_l).length
    lower_len = (wr_l - el_l).length
    max_reach = (upper_len + lower_len) * 0.994  # ~171-174 deg natural lockout

    for frame in range(bench_scene.frame_start, bench_scene.frame_end + 2):
        bench_scene.frame_set(frame)
        shaft = bar.location.copy()
        # Ensure wrist seated tightly under bar stays within comfortable lockout arm reach (idempotent!)
        sh_w = BODY_TO_WORLD @ sh_l
        test_wrist = shaft + Vector((0.420, 0.011, -0.068))
        if (test_wrist - sh_w).length > max_reach:
            dx = test_wrist.x - sh_w.x
            dy = test_wrist.y - sh_w.y
            max_dz = sqrt(max(1e-6, max_reach * max_reach - dx * dx - dy * dy))
            new_bar_z = sh_w.z + max_dz + 0.068
            if new_bar_z < bar.location.z:
                bar.location.z = new_bar_z
                bar.keyframe_insert("location", frame=frame)
                shaft = bar.location.copy()

        for side, sign in grips.items():
            shoulder, elbow, wrist = [
                rig.data.bones[f"{name}.{side}"].head_local.copy()
                for name in ("upperarm01", "lowerarm01", "wrist")
            ]
            # Seat heel of palm solidly directly beneath the 31mm grip shaft
            wrist_world = shaft + Vector((sign * 0.420, 0.011, -0.068))
            elbow_world = solve_joint(
                BODY_TO_WORLD @ shoulder,
                wrist_world,
                (elbow - shoulder).length,
                (wrist - elbow).length,
                Vector((sign * 0.38, -0.30, -0.90)),
            )
            elbow_goal = WORLD_TO_BODY @ elbow_world
            wrist_goal = WORLD_TO_BODY @ wrist_world
            upper = (elbow - shoulder).rotation_difference(elbow_goal - shoulder).to_matrix()
            pitch = Matrix.Rotation(radians(8.5), 3, "X")
            radial = Matrix.Rotation(radians(sign * 4.5), 3, "Y")
            hand = BODY_ROT @ radial @ pitch @ WORLD_ROT @ hand_rotation(rig, side, sign)
            fore = (hand @ (wrist - elbow)).rotation_difference(wrist_goal - elbow_goal).to_matrix() @ hand

            matrices = {}
            for names, start, goal, rotation in (
                (("upperarm01", "upperarm02"), shoulder, shoulder, upper),
                (("lowerarm01", "lowerarm02"), elbow, elbow_goal, fore),
                (("wrist",), wrist, wrist_goal, hand),
            ):
                place_segment(rig, [f"{name}.{side}" for name in names], start, goal, rotation, matrices)

            # Place metacarpals solidly with hand
            hand_xform = Matrix.Translation(wrist_goal - hand @ wrist) @ hand.to_4x4()
            for mname in ("metacarpal1", "metacarpal2", "metacarpal3", "metacarpal4"):
                bone = rig.pose.bones[f"{mname}.{side}"]
                place_bone(bone, hand_xform @ bone.bone.matrix_local, matrices)

            # Curl all 4 fingers tightly onto the knurled shaft
            index_mid = None
            index_tip = None
            for digit, radii in TIGHT_DIGIT_RADII.items():
                width = sign * (-0.0012, 0.0004, 0.0020, 0.0036)[digit - 2]
                for section, radius in enumerate(radii, 1):
                    bone = rig.pose.bones[f"finger{digit}-{section}.{side}"]
                    world_joint = BODY_TO_WORLD @ _local_goal(bone, matrices).translation
                    tip = _curl_tight(
                        world_joint,
                        shaft,
                        bone.bone.length,
                        width * (1.15 - 0.20 * section),
                        radius,
                        0.0046 - 0.0005 * (section - 1),
                    )
                    _steer_bone(bone, world_joint, tip, matrices)
                    if digit == 2 and section == 2:
                        index_mid = tip
                    if digit == 2 and section == 3:
                        index_tip = tip

            # Wrap thumb tightly over front-bottom of bar locking onto index/middle finger
            thumb = [rig.pose.bones[f"finger1-{n}.{side}"] for n in range(1, 4)]
            root = BODY_TO_WORLD @ _local_goal(thumb[0], matrices).translation
            anchors = _tight_thumb_chain(root, shaft, sign, [b.bone.length for b in thumb], index_mid, index_tip)
            for bone, start_pt, end_pt in zip(thumb, anchors, anchors[1:]):
                _steer_bone(bone, start_pt, end_pt, matrices)

            for bname in matrices:
                pb = rig.pose.bones[bname]
                pb.keyframe_insert("rotation_quaternion", frame=frame, group=pb.name)
                pb.keyframe_insert("location", frame=frame, group=pb.name)
    bench_scene.frame_set(bench_scene.frame_start)


def make_shorts_uv_bake_material():
    """Bake a razor-sharp 2K anti-aliased shorts mask directly from rest-pose 3D object coordinates.
    Waistband sits cleanly below navel; thigh hems follow a natural athletic compression-short cut.
    """
    mat = bpy.data.materials.new("__Shorts_UV_Bake_Mat__")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Abs(X)
    abs_x = nt.nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["X"], abs_x.inputs[0])

    # Waistband plane: z <= 1.000 + 0.08 * y  (clean crisp 3mm feather for smooth anti-aliasing)
    y_tilt = nt.nodes.new("ShaderNodeMath")
    y_tilt.operation = "MULTIPLY"
    y_tilt.inputs[1].default_value = 0.08
    nt.links.new(sep.outputs["Y"], y_tilt.inputs[0])

    z_waist = nt.nodes.new("ShaderNodeMath")
    z_waist.operation = "SUBTRACT"
    nt.links.new(sep.outputs["Z"], z_waist.inputs[0])
    nt.links.new(y_tilt.outputs["Value"], z_waist.inputs[1])

    below_waist = nt.nodes.new("ShaderNodeMapRange")
    below_waist.interpolation_type = "SMOOTHSTEP"
    below_waist.inputs["From Min"].default_value = 0.996
    below_waist.inputs["From Max"].default_value = 1.001
    below_waist.inputs["To Min"].default_value = 1.0
    below_waist.inputs["To Max"].default_value = 0.0
    nt.links.new(z_waist.outputs["Value"], below_waist.inputs["Value"])

    # Mid-thigh hem: z >= 0.722 + 0.14 * abs(x)  (crisp slightly angled athletic compression hem!)
    x_slope = nt.nodes.new("ShaderNodeMath")
    x_slope.operation = "MULTIPLY"
    x_slope.inputs[1].default_value = 0.14
    nt.links.new(abs_x.outputs["Value"], x_slope.inputs[0])

    z_hem = nt.nodes.new("ShaderNodeMath")
    z_hem.operation = "SUBTRACT"
    nt.links.new(sep.outputs["Z"], z_hem.inputs[0])
    nt.links.new(x_slope.outputs["Value"], z_hem.inputs[1])

    above_hem = nt.nodes.new("ShaderNodeMapRange")
    above_hem.interpolation_type = "SMOOTHSTEP"
    above_hem.inputs["From Min"].default_value = 0.718
    above_hem.inputs["From Max"].default_value = 0.723
    above_hem.inputs["To Min"].default_value = 0.0
    above_hem.inputs["To Max"].default_value = 1.0
    nt.links.new(z_hem.outputs["Value"], above_hem.inputs["Value"])

    # Exclude arms/hands (abs(x) < 0.24)
    in_pelvis = nt.nodes.new("ShaderNodeMapRange")
    in_pelvis.inputs["From Min"].default_value = 0.23
    in_pelvis.inputs["From Max"].default_value = 0.26
    in_pelvis.inputs["To Min"].default_value = 1.0
    in_pelvis.inputs["To Max"].default_value = 0.0
    nt.links.new(abs_x.outputs["Value"], in_pelvis.inputs["Value"])

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(below_waist.outputs["Result"], m1.inputs[0])
    nt.links.new(above_hem.outputs["Result"], m1.inputs[1])

    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(in_pelvis.outputs["Result"], m2.inputs[1])

    nt.links.new(m2.outputs["Value"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


# --- Full Diego Ecorche Registration & 17-Muscle Classification ---

def diego_converter(p):
    scale = 0.02548
    return Vector(((p.x + 0.0889) * scale, (p.y - 2.45) * scale, (p.z + 43.12) * scale))


def remap_segment(src, dst, p):
    line = src[1] - src[0]
    target = dst[1] - dst[0]
    t = (p - src[0]).dot(line) / line.length_squared
    offset = p - (src[0] + line * t)
    return dst[0] + target * t + line.rotation_difference(target) @ offset


def diego_transform(point, joints):
    x, y, z = point
    width = abs(x)
    sign = 1.0 if x >= 0.0 else -1.0
    dest = joints["L" if sign > 0.0 else "R"]
    raw = [
        (7.28, 3.22, 11.96), (10.50, 4.64, 0.27), (12.03, 0.88, -10.35),
        (3.72, 1.63, -6.97), (4.08, 1.80, -24.93), (4.80, 3.44, -39.67),
    ]
    rolled = [diego_converter(Vector((sign * ax - 0.0889, ay, az))) for ax, ay, az in raw]
    s, e, w, h, k, a = rolled

    result = Vector((x * 0.99, y, z - 0.013 * smooth(0.94, 1.38, z)))
    thigh = remap_segment((h, k), (dest[3], dest[4]), point)
    calf = remap_segment((k, a), (dest[4], dest[5]), point)
    leg = calf.lerp(thigh, smooth(k.z - 0.049, k.z + 0.049, z))
    result = leg.lerp(result, smooth(0.865, 0.988, z))

    upper = remap_segment((s, e), (dest[0], dest[1]), point)
    fore = remap_segment((e, w), (dest[1], dest[2]), point)
    arm = fore.lerp(upper, smooth(e.z - 0.044, e.z + 0.042, z))
    edge = 0.214 - 0.055 * smooth(1.09, 1.39, z)
    arm_amount = smooth(edge - 0.025, edge + 0.027, width) * smooth(0.704, 0.834, z)
    arm_amount *= 1.0 - smooth(1.441, 1.488, z)
    return result.lerp(arm, arm_amount)


MUSCLE_INDEX = {name: i for i, name in enumerate(MUSCLES)}


def classify_diego_island(obj_name, center, pts_meter):
    """Map every Diego connected muscle island to one of the 17 catalog MUSCLES, or -1 (tendon)."""
    if obj_name == "Object_11":
        return -1  # Tendons / Aponeuroses / Fascia
    cx, cy, cz = center
    ax = abs(cx)

    if obj_name == "Object_23":
        # Pectoralis major vs Rectus abdominis vs External obliques
        if cz > 1.245 and cy < 0.01:
            return MUSCLE_INDEX["chest"]
        if ax < 0.072 and cy < -0.06:
            return MUSCLE_INDEX["abs"]
        return MUSCLE_INDEX["obliques"]
    if obj_name == "Object_5":
        # Deltoids (outer cap) vs Infraspinatus / Teres (upper-back)
        if ax > 0.165:
            return MUSCLE_INDEX["deltoids"]
        return MUSCLE_INDEX["upper-back"]
    if obj_name == "Object_33":
        # Biceps (anterior) vs Triceps (posterior/lateral)
        if cy < 0.015:
            return MUSCLE_INDEX["biceps"]
        return MUSCLE_INDEX["triceps"]
    if obj_name in ("Object_31", "Object_21"):
        return MUSCLE_INDEX["forearm"]
    if obj_name == "Object_13":
        # Trapezius (upper midline/neck-shoulder), Serratus (front-side ribs -> obliques),
        # Latissimus dorsi / rhomboids (upper-back), lumbar erectors (lower-back)
        if cy < 0.005 and ax > 0.115 and cz < 1.32:
            return MUSCLE_INDEX["obliques"]
        if cz > 1.315 and ax < 0.125:
            return MUSCLE_INDEX["trapezius"]
        if cz < 1.135 and ax < 0.085:
            return MUSCLE_INDEX["lower-back"]
        return MUSCLE_INDEX["upper-back"]
    if obj_name == "Object_3":
        return MUSCLE_INDEX["gluteal"]
    if obj_name == "Object_17":
        return MUSCLE_INDEX["quadriceps"]
    if obj_name == "Object_27":
        return MUSCLE_INDEX["adductors"]
    if obj_name == "Object_9":
        return MUSCLE_INDEX["hamstring"]
    if obj_name == "Object_7":
        return MUSCLE_INDEX["calves"]
    if obj_name == "Object_25":
        return MUSCLE_INDEX["tibialis"]
    if obj_name == "Object_19":
        return MUSCLE_INDEX["neck"]
    return -1


def build_diego_bake_source(diego_glb, joints, bake_scene):
    """Import FULL Diego ecorche (all 17 muscle groups + tendons, excluding face & bones),
    register into our lean athletic body rest space, and label every face with muscle_id & tendon_flag.
    """
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(diego_glb), merge_vertices=True)
    imported = [o for o in bpy.data.objects if o not in before]

    all_pts = []
    all_faces = []
    face_muscle_ids = []
    face_is_tendon = []

    for obj in imported:
        if obj.type != "MESH" or obj.name in ("Object_15", "Object_29"):
            continue
        raw_world = [obj.matrix_world @ v.co for v in obj.data.vertices]
        orig_m = [diego_converter(p) for p in raw_world]

        # Connected component labeling per Diego mesh object
        n_v = len(orig_m)
        parent = list(range(n_v))

        def root(idx):
            while idx != parent[idx]:
                parent[idx] = parent[parent[idx]]
                idx = parent[idx]
            return idx

        for e in obj.data.edges:
            a, b = e.vertices
            parent[root(a)] = root(b)
        groups = defaultdict(list)
        for i in range(n_v):
            groups[root(i)].append(i)

        vert_muscle = [-1] * n_v
        for ids in groups.values():
            pts_g = [orig_m[i] for i in ids]
            center = sum(pts_g, Vector()) / len(pts_g)
            mid = classify_diego_island(obj.name, center, pts_g)
            for i in ids:
                vert_muscle[i] = mid

        # Register vertices to our athletic body space (apply subtle macro offset too!)
        reg_pts = []
        for p_m in orig_m:
            q = diego_transform(p_m, joints)
            # Apply 75% of the same smooth athletic macro offset so Diego sits flush inside/on skin
            approx_n = Vector((q.x, q.y, 0.0))
            if approx_n.length > 1e-4:
                approx_n.normalize()
            else:
                approx_n = Vector((0.0, -1.0, 0.0))
            q = q + athletic_macro_offset(q, approx_n, joints) * 0.72
            reg_pts.append(q)

        is_tendon = 1.0 if obj.name == "Object_11" else 0.0
        idx_map = {}
        for poly in obj.data.polygons:
            keep = [orig_m[i] for i in poly.vertices]
            # Exclude head/face (>1.485) and feet soles (<0.070) and distal hands
            if any(pt.z > 1.495 or pt.z < 0.068 for pt in keep):
                continue
            if any(pt.z < 0.835 and abs(pt.x) > 0.245 for pt in keep):
                continue
            f_ids = []
            for vi in poly.vertices:
                if vi not in idx_map:
                    idx_map[vi] = len(all_pts)
                    all_pts.append(reg_pts[vi])
                f_ids.append(idx_map[vi])
            all_faces.append(f_ids)

            # Refine lower-back vs upper-back and assign back/shoulder tendon strips cleanly for atlas
            mid_v = vert_muscle[poly.vertices[0]]
            fc = sum((reg_pts[vi] for vi in poly.vertices), Vector()) / len(poly.vertices)
            if obj.name == "Object_13" and fc.y > 0.025 and abs(fc.x) < 0.072 and 0.96 < fc.z < 1.16:
                mid_v = MUSCLE_INDEX["lower-back"]
            elif obj.name == "Object_11":
                if fc.y > 0.025 and abs(fc.x) < 0.068 and 0.97 < fc.z < 1.16:
                    mid_v = MUSCLE_INDEX["lower-back"]
                elif fc.y > 0.020 and abs(fc.x) < 0.055 and 1.16 <= fc.z < 1.48:
                    mid_v = MUSCLE_INDEX["trapezius"]
                elif fc.y > 0.015 and abs(fc.x) >= 0.055 and abs(fc.x) < 0.165 and 1.16 <= fc.z < 1.42:
                    mid_v = MUSCLE_INDEX["upper-back"]
                elif fc.y > 0.015 and abs(fc.x) < 0.155 and 0.78 < fc.z <= 0.97:
                    mid_v = MUSCLE_INDEX["gluteal"]
            face_muscle_ids.append(mid_v)
            face_is_tendon.append(is_tendon)

    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)

    mesh = bpy.data.meshes.new("__Diego_Bake_Source__")
    mesh.from_pydata(all_pts, [], all_faces)
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.update()

    # Store per-face attributes for bake shaders
    t_attr = mesh.attributes.new("tendon_mask", "FLOAT", "FACE")
    t_attr.data.foreach_set("value", np.asarray(face_is_tendon, dtype=np.float32))
    m_attr = mesh.attributes.new("muscle_id", "INT", "FACE")
    m_attr.data.foreach_set("value", np.asarray(face_muscle_ids, dtype=np.int32))

    # Also store 6 RGB pack attributes (18 channels for 17 muscles) on FACE domain
    m_arr = np.asarray(face_muscle_ids, dtype=np.int32)
    for pack_i in range(6):
        rgb = np.zeros((len(all_faces), 4), dtype=np.float32)
        rgb[:, 3] = 1.0
        for ch in range(3):
            idx = pack_i * 3 + ch
            if idx < len(MUSCLES):
                rgb[:, ch] = (m_arr == idx).astype(np.float32)
        col_attr = mesh.attributes.new(f"muscle_pack_{pack_i}", "FLOAT_COLOR", "FACE")
        col_attr.data.foreach_set("color", rgb.ravel())

    src_obj = bpy.data.objects.new("__Diego_Bake_Source__", mesh)
    bake_scene.collection.objects.link(src_obj)
    return src_obj


def make_detail_bake_material():
    """Emission bake material encoding:
    R = Deep Inter-Muscle Separation Crease (AO distance=0.036)
    G = Fine Directional Muscle Fiber Striations (Pointiness + micro-AO distance=0.008)
    B = Tendon / Aponeurosis Mask (from Diego Object_11)
    """
    mat = bpy.data.materials.new("__Diego_Detail_Bake_Mat__")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    comb = nt.nodes.new("ShaderNodeCombineColor")

    # R: Inter-muscle separation crease via short-range local AO
    ao_sep = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_sep.samples = 16
    ao_sep.only_local = True
    ao_sep.inputs["Distance"].default_value = 0.036
    sep_map = nt.nodes.new("ShaderNodeMapRange")
    sep_map.interpolation_type = "SMOOTHSTEP"
    sep_map.inputs["From Min"].default_value = 0.16
    sep_map.inputs["From Max"].default_value = 0.88
    sep_map.inputs["To Min"].default_value = 0.0
    sep_map.inputs["To Max"].default_value = 1.0
    nt.links.new(ao_sep.outputs["AO"], sep_map.inputs["Value"])
    nt.links.new(sep_map.outputs["Result"], comb.inputs["Red"])

    # G: Fine directional muscle fiber striations (Pointiness + micro-AO)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    pt_map = nt.nodes.new("ShaderNodeMapRange")
    pt_map.inputs["From Min"].default_value = 0.455
    pt_map.inputs["From Max"].default_value = 0.545
    pt_map.inputs["To Min"].default_value = 0.0
    pt_map.inputs["To Max"].default_value = 1.0
    nt.links.new(geom.outputs["Pointiness"], pt_map.inputs["Value"])

    ao_micro = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_micro.samples = 16
    ao_micro.only_local = True
    ao_micro.inputs["Distance"].default_value = 0.009
    micro_map = nt.nodes.new("ShaderNodeMapRange")
    micro_map.inputs["From Min"].default_value = 0.42
    micro_map.inputs["From Max"].default_value = 0.98
    micro_map.inputs["To Min"].default_value = 0.0
    micro_map.inputs["To Max"].default_value = 1.0
    nt.links.new(ao_micro.outputs["AO"], micro_map.inputs["Value"])

    fiber_mix = nt.nodes.new("ShaderNodeMix")
    fiber_mix.data_type = "FLOAT"
    fiber_mix.inputs["Factor"].default_value = 0.45
    nt.links.new(pt_map.outputs["Result"], fiber_mix.inputs["A"])
    nt.links.new(micro_map.outputs["Result"], fiber_mix.inputs["B"])
    nt.links.new(fiber_mix.outputs["Result"], comb.inputs["Green"])

    # B: Tendon / Aponeurosis mask
    t_attr = nt.nodes.new("ShaderNodeAttribute")
    t_attr.attribute_name = "tendon_mask"
    nt.links.new(t_attr.outputs["Fac"], comb.inputs["Blue"])

    nt.links.new(comb.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_pack_bake_material(pack_i):
    mat = bpy.data.materials.new(f"__Diego_Mask_Bake_{pack_i}__")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = f"muscle_pack_{pack_i}"
    nt.links.new(attr.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def create_bake_image(name, size, is_float=False):
    old = bpy.data.images.get(name)
    if old is not None:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(name, width=size, height=size, alpha=False, float_buffer=is_float)
    img.colorspace_settings.name = "Non-Color"
    return img


def bake_diego_anatomy(skin, base, diego_glb, joints, preview_dir):
    """Run Cycles GPU Selected-to-Active baking from FULL Diego ecorche onto our clean athletic mesh."""
    bake_scene = bpy.data.scenes.new("__Bake_Scene__")
    prev_scene = bpy.context.window.scene
    bpy.context.window.scene = bake_scene
    configure_cycles_gpu(bake_scene)
    bake_scene.cycles.samples = 16
    bake_scene.cycles.use_denoising = False

    # Create temporary shapekey-free rest-pose clone of athletic skin mesh for baking
    target_mesh = base.data.copy()
    coords = np.empty(len(skin.data.vertices) * 3, dtype=np.float32)
    skin.data.vertices.foreach_get("co", coords)
    target_mesh.vertices.foreach_set("co", coords)
    target_mesh.update()
    target_obj = bpy.data.objects.new("__Bake_Target__", target_mesh)
    bake_scene.collection.objects.link(target_obj)
    target_obj.modifiers.clear()
    target_obj.matrix_world = Matrix.Identity(4)

    # Target bake material with image texture node
    tmat = bpy.data.materials.new("__Bake_Target_Mat__")
    tmat.use_nodes = True
    tnt = tmat.node_tree
    tex_node = tnt.nodes.new("ShaderNodeTexImage")
    target_mesh.materials.clear()
    target_mesh.materials.append(tmat)

    src_obj = build_diego_bake_source(diego_glb, joints, bake_scene)

    bake_scene.render.bake.use_selected_to_active = True
    bake_scene.render.bake.cage_extrusion = 0.044
    bake_scene.render.bake.max_ray_distance = 0.095
    bake_scene.render.bake.margin = 20
    if hasattr(bake_scene.render.bake, "margin_type"):
        bake_scene.render.bake.margin_type = "EXTEND"
    bake_scene.render.bake.use_clear = True

    def clean_baked_maps(normal_img, detail_img, preview_dir):
        """Sanitize armpit/navel/crotch ray-miss backface artifacts, deep-pocket black blotches,
        and single-pixel UV-seam spikes on the forearm.
        """
        n_w, n_h = normal_img.size
        n_pix = np.empty(n_w * n_h * 4, dtype=np.float32)
        normal_img.pixels.foreach_get(n_pix)
        n_arr = n_pix.reshape((n_h, n_w, 4))

        d_w, d_h = detail_img.size
        d_pix = np.empty(d_w * d_h * 4, dtype=np.float32)
        detail_img.pixels.foreach_get(d_pix)
        d_arr = d_pix.reshape((d_h, d_w, 4))

        # 1. Detect backface hits or grazing ray-misses where tangent-space normal Z < 0.68
        nz = n_arr[:, :, 2]
        bad_weight = np.clip((0.70 - nz) / 0.18, 0.0, 1.0)
        deep_pocket = np.clip((0.10 - d_arr[:, :, 0]) / 0.09, 0.0, 1.0)
        fix_w = np.maximum(bad_weight, deep_pocket * 0.85)

        n_arr[:, :, 0] = n_arr[:, :, 0] * (1.0 - fix_w) + 0.5 * fix_w
        n_arr[:, :, 1] = n_arr[:, :, 1] * (1.0 - fix_w) + 0.5 * fix_w
        n_arr[:, :, 2] = n_arr[:, :, 2] * (1.0 - fix_w) + 1.0 * fix_w

        # 2. Suppress isolated 1-pixel normal seam spikes (like the hairline forearm UV seam)
        pad = np.pad(n_arr[:, :, :3], ((1, 1), (1, 1), (0, 0)), mode="edge")
        neigh_mean = (
            pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]
        ) * 0.25
        diff = np.linalg.norm(n_arr[:, :, :3] - neigh_mean, axis=2)
        spike_w = np.clip((diff - 0.14) / 0.18, 0.0, 1.0)[:, :, None]
        n_arr[:, :, :3] = n_arr[:, :, :3] * (1.0 - spike_w) + neigh_mean * spike_w

        # 3. Sanitize detail pack: raise armpit/backface blotches cleanly & enforce natural crease floor
        d_arr[:, :, 0] = np.clip(d_arr[:, :, 0] * (1.0 - fix_w) + 0.78 * fix_w, 0.22, 1.0)
        d_arr[:, :, 1] = np.clip(d_arr[:, :, 1] * (1.0 - fix_w) + 0.52 * fix_w, 0.0, 1.0)
        d_arr[:, :, 2] = d_arr[:, :, 2] * (1.0 - bad_weight)

        normal_img.pixels.foreach_set(n_arr.ravel())
        normal_img.filepath_raw = str(preview_dir / f"{normal_img.name}.png")
        normal_img.save()
        normal_img.pack()

        detail_img.pixels.foreach_set(d_arr.ravel())
        detail_img.filepath_raw = str(preview_dir / f"{detail_img.name}.png")
        detail_img.save()
        detail_img.pack()

    def do_bake(img, bake_type, src_mat=None, save_and_pack=True):
        if src_mat is not None:
            src_obj.data.materials.clear()
            src_obj.data.materials.append(src_mat)
        tex_node.image = img
        tnt.nodes.active = tex_node
        bpy.ops.object.select_all(action="DESELECT")
        src_obj.select_set(True)
        target_obj.select_set(True)
        bpy.context.view_layer.objects.active = target_obj
        bpy.ops.object.bake(type=bake_type)
        if save_and_pack:
            out_path = preview_dir / f"{img.name}.png"
            img.filepath_raw = str(out_path)
            img.file_format = "PNG"
            img.save()
            img.pack()

    # 1. Bake 2048x2048 Tangent-Space Normal Map
    normal_img = create_bake_image("anatomy_normal_2k", 2048, is_float=True)
    bg = np.zeros((2048 * 2048, 4), dtype=np.float32)
    bg[:, 0] = 0.5
    bg[:, 1] = 0.5
    bg[:, 2] = 1.0
    bg[:, 3] = 1.0
    normal_img.pixels.foreach_set(bg.ravel())
    bake_scene.render.bake.use_clear = False
    bake_scene.render.bake.normal_space = "TANGENT"
    do_bake(normal_img, "NORMAL", save_and_pack=False)

    # 2. Bake 2048x2048 Detail Pack (R=Inter-muscle AO creases, G=Fiber striations, B=Tendon mask)
    detail_img = create_bake_image("anatomy_detail_2k", 2048, is_float=False)
    bg_d = np.zeros((2048 * 2048, 4), dtype=np.float32)
    bg_d[:, 0] = 1.0
    bg_d[:, 1] = 0.5
    bg_d[:, 2] = 0.0
    bg_d[:, 3] = 1.0
    detail_img.pixels.foreach_set(bg_d.ravel())
    detail_mat = make_detail_bake_material()
    bake_scene.render.bake.use_clear = False
    do_bake(detail_img, "EMIT", detail_mat, save_and_pack=False)
    bpy.data.materials.remove(detail_mat)

    # Sanitize backface/armpit blotches before saving & packing
    clean_baked_maps(normal_img, detail_img, preview_dir)

    # 3. Bake 6 x 1024x1024 crisp 17-Muscle Region Masks from Diego anatomical islands
    # Full cage covers thick athletic quads/glutes; Arm gate prevents ribcage-to-arm bleed!
    bake_scene.cycles.samples = 4
    bake_scene.render.bake.use_clear = True
    bake_scene.render.bake.cage_extrusion = 0.046
    bake_scene.render.bake.max_ray_distance = 0.085
    bake_scene.render.bake.margin = 12
    mask_imgs = []
    for pack_i in range(6):
        m_img = create_bake_image(f"anatomy_mask_pack_{pack_i}", 1024, is_float=False)
        pmat = make_pack_bake_material(pack_i)
        do_bake(m_img, "EMIT", pmat)
        bpy.data.materials.remove(pmat)
        mask_imgs.append(m_img)

    # 4. Bake 2048x2048 razor-sharp UV shorts mask directly onto body UV (self-bake, no separate 3D shorts!)
    shorts_img = create_bake_image("anatomy_shorts_2k", 2048, is_float=False)
    smat = make_shorts_uv_bake_material()
    snt = smat.node_tree
    stex = snt.nodes.new("ShaderNodeTexImage")
    stex.image = shorts_img
    snt.nodes.active = stex
    target_mesh.materials.clear()
    target_mesh.materials.append(smat)
    bake_scene.render.bake.use_selected_to_active = False
    bake_scene.render.bake.use_clear = True
    bake_scene.render.bake.margin = 16
    bake_scene.cycles.samples = 4
    bpy.ops.object.select_all(action="DESELECT")
    target_obj.select_set(True)
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.bake(type="EMIT")
    shorts_img.filepath_raw = str(preview_dir / "anatomy_shorts_2k.png")
    shorts_img.file_format = "PNG"
    shorts_img.save()
    shorts_img.pack()
    bpy.data.materials.remove(smat)

    # Cleanup temporary bake scene & objects
    bpy.context.window.scene = prev_scene
    bpy.data.objects.remove(src_obj, do_unlink=True)
    bpy.data.objects.remove(target_obj, do_unlink=True)
    bpy.data.meshes.remove(target_mesh)
    bpy.data.materials.remove(tmat)
    bpy.data.scenes.remove(bake_scene)

    return normal_img, detail_img, mask_imgs, shorts_img


def build_hevy_skin_material(normal_img, detail_img, mask_imgs, shorts_img, weights):
    """Build crisp Hevy / original-pack anatomical illustration shader with on-body 2K UV shorts,
    rich deep red highlights, pronounced 360px-legible creases/fibers, and subtle graphic rim contour.
    Preserves render_bench.py's exact 17-muscle MIX_RGB + upstream Map Range API!
    """
    mat = bpy.data.materials.get(SKIN_MAT) or bpy.data.materials.new(SKIN_MAT)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (2200, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1900, 0)
    bsdf.inputs["Specular IOR Level"].default_value = 0.36
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.03
        bsdf.inputs["Coat Roughness"].default_value = 0.45
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Detail mask & Arm gate
    dmask_attr = nt.nodes.new("ShaderNodeAttribute")
    dmask_attr.attribute_name = "Detail mask"
    dmask_attr.location = (-1200, -400)
    arm_gate_attr = nt.nodes.new("ShaderNodeAttribute")
    arm_gate_attr.attribute_name = "Arm gate"
    arm_gate_attr.location = (-1200, -560)

    # 2K Razor-Sharp On-Body Shorts Mask (toggleable via Shorts strength node for 17-muscle color atlas)
    shorts_tex = nt.nodes.new("ShaderNodeTexImage")
    shorts_tex.image = shorts_img
    shorts_tex.location = (-1200, -760)
    shorts_toggle = nt.nodes.new("ShaderNodeMath")
    shorts_toggle.label = "Shorts strength"
    shorts_toggle.operation = "MULTIPLY"
    shorts_toggle.inputs[1].default_value = 1.0
    shorts_toggle.location = (-900, -760)
    nt.links.new(shorts_tex.outputs["Color"], shorts_toggle.inputs[0])

    # Effective body-skin detail mask: attenuate muscle detail underneath shorts smoothly
    not_shorts = nt.nodes.new("ShaderNodeMapRange")
    not_shorts.location = (-680, -760)
    not_shorts.inputs["From Min"].default_value = 0.0
    not_shorts.inputs["From Max"].default_value = 1.0
    not_shorts.inputs["To Min"].default_value = 1.0
    not_shorts.inputs["To Max"].default_value = 0.22  # Keep faint 3D hip/glute contour under compression fabric
    nt.links.new(shorts_toggle.outputs["Value"], not_shorts.inputs["Value"])

    eff_detail = nt.nodes.new("ShaderNodeMath")
    eff_detail.operation = "MULTIPLY"
    eff_detail.location = (-460, -460)
    nt.links.new(dmask_attr.outputs["Fac"], eff_detail.inputs[0])
    nt.links.new(not_shorts.outputs["Result"], eff_detail.inputs[1])

    # Baked Detail Pack (R=Creases, G=Fibers, B=Tendon)
    detail_tex = nt.nodes.new("ShaderNodeTexImage")
    detail_tex.image = detail_img
    detail_tex.location = (-1200, 0)
    sep_det = nt.nodes.new("ShaderNodeSeparateColor")
    sep_det.location = (-900, 0)
    nt.links.new(detail_tex.outputs["Color"], sep_det.inputs["Color"])

    tendon_masked = nt.nodes.new("ShaderNodeMath")
    tendon_masked.operation = "MULTIPLY"
    tendon_masked.location = (-650, -160)
    nt.links.new(sep_det.outputs["Blue"], tendon_masked.inputs[0])
    nt.links.new(eff_detail.outputs["Value"], tendon_masked.inputs[1])

    # Inactive Base Color: richer mid-silver gray so 360px abs/chest/arms have deep 3D sculptural shading
    base_mix = nt.nodes.new("ShaderNodeMixRGB")
    base_mix.label = "Inactive skin and silvery tendons"
    base_mix.location = (-400, 300)
    base_mix.inputs[1].default_value = (0.43, 0.45, 0.485, 1.0)   # Rich sculpted silver-gray
    base_mix.inputs[2].default_value = (0.76, 0.78, 0.815, 1.0)   # Bright crisp tendon silver-white
    nt.links.new(tendon_masked.outputs["Value"], base_mix.inputs["Fac"])

    pack_seps = []
    for pack_i, m_img in enumerate(mask_imgs):
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = m_img
        tx.location = (-1200, 450 + pack_i * 260)
        sp = nt.nodes.new("ShaderNodeSeparateColor")
        sp.location = (-900, 450 + pack_i * 260)
        nt.links.new(tx.outputs["Color"], sp.inputs["Color"])
        pack_seps.append(sp)

    ch_names = ("Red", "Green", "Blue")
    current_col = base_mix.outputs["Color"]

    tendon_keep = nt.nodes.new("ShaderNodeMapRange")
    tendon_keep.location = (-400, -160)
    tendon_keep.inputs["From Min"].default_value = 0.0
    tendon_keep.inputs["From Max"].default_value = 1.0
    tendon_keep.inputs["To Min"].default_value = 1.0
    tendon_keep.inputs["To Max"].default_value = 0.40
    nt.links.new(tendon_masked.outputs["Value"], tendon_keep.inputs["Value"])

    for idx, name in enumerate(MUSCLES):
        pack_i, ch_i = divmod(idx, 3)
        y_off = 300 + idx * 140

        baked_sock = pack_seps[pack_i].outputs[ch_names[ch_i]]
        v_attr = nt.nodes.new("ShaderNodeAttribute")
        v_attr.attribute_name = name
        v_attr.location = (-650, y_off)

        comb_m = nt.nodes.new("ShaderNodeMath")
        comb_m.operation = "MAXIMUM"
        comb_m.location = (-420, y_off)
        v_scale = nt.nodes.new("ShaderNodeMath")
        v_scale.operation = "MULTIPLY"
        v_scale.location = (-530, y_off - 40)
        v_scale.inputs[1].default_value = 0.35 if name in ("chest", "deltoids", "triceps", "biceps", "abs", "quadriceps", "calves") else 0.72
        nt.links.new(v_attr.outputs["Fac"], v_scale.inputs[0])
        nt.links.new(baked_sock, comb_m.inputs[0])
        nt.links.new(v_scale.outputs["Value"], comb_m.inputs[1])

        gate_d = nt.nodes.new("ShaderNodeMath")
        gate_d.operation = "MULTIPLY"
        gate_d.location = (-260, y_off)
        nt.links.new(comb_m.outputs["Value"], gate_d.inputs[0])
        nt.links.new(dmask_attr.outputs["Fac"], gate_d.inputs[1])
        gated_sock = gate_d.outputs["Value"]
        if name in ("deltoids", "biceps", "triceps", "forearm"):
            gate_arm = nt.nodes.new("ShaderNodeMath")
            gate_arm.operation = "MULTIPLY"
            gate_arm.location = (-180, y_off)
            nt.links.new(gated_sock, gate_arm.inputs[0])
            nt.links.new(arm_gate_attr.outputs["Fac"], gate_arm.inputs[1])
            gated_sock = gate_arm.outputs["Value"]

        gate_t = nt.nodes.new("ShaderNodeMath")
        gate_t.operation = "MULTIPLY"
        gate_t.location = (-100, y_off)
        nt.links.new(gated_sock, gate_t.inputs[0])
        nt.links.new(tendon_keep.outputs["Result"], gate_t.inputs[1])

        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.label = f"{name} exercise strength"
        mr.interpolation_type = "SMOOTHSTEP"
        mr.location = (80, y_off)
        mr.inputs["From Min"].default_value = 0.28
        mr.inputs["From Max"].default_value = 0.58
        weight = weights.get(name, 0)
        mr.inputs["To Max"].default_value = float(bool(weight))
        nt.links.new(gate_t.outputs["Value"], mr.inputs["Value"])

        brush = nt.nodes.new("ShaderNodeMixRGB")
        brush.label = name
        brush.location = (280, y_off)
        brush.inputs[2].default_value = PALETTE.get(weight, PALETTE[1])
        nt.links.new(mr.outputs["Result"], brush.inputs["Fac"])
        nt.links.new(current_col, brush.inputs[1])
        current_col = brush.outputs["Color"]

    # --- Inter-Muscle Separation Crease Darkening (R channel) ---
    crease_strength = nt.nodes.new("ShaderNodeMapRange")
    crease_strength.location = (550, 80)
    crease_strength.interpolation_type = "SMOOTHSTEP"
    crease_strength.inputs["From Min"].default_value = 0.22
    crease_strength.inputs["From Max"].default_value = 0.88
    crease_strength.inputs["To Min"].default_value = 0.20   # Bold crisp inter-muscle boundaries legible at 360px!
    crease_strength.inputs["To Max"].default_value = 1.00
    nt.links.new(sep_det.outputs["Red"], crease_strength.inputs["Value"])

    crease_masked = nt.nodes.new("ShaderNodeMix")
    crease_masked.data_type = "FLOAT"
    crease_masked.location = (740, 80)
    crease_masked.inputs["A"].default_value = 1.0
    nt.links.new(eff_detail.outputs["Value"], crease_masked.inputs["Factor"])
    nt.links.new(crease_strength.outputs["Result"], crease_masked.inputs["B"])

    mult_crease = nt.nodes.new("ShaderNodeMixRGB")
    mult_crease.blend_type = "MULTIPLY"
    mult_crease.label = "Crisp inter-muscle boundary creases"
    mult_crease.location = (920, 220)
    mult_crease.inputs["Fac"].default_value = 0.96
    nt.links.new(current_col, mult_crease.inputs[1])
    nt.links.new(crease_masked.outputs["Result"], mult_crease.inputs[2])

    # --- Fine Directional Muscle Fiber Striations (G channel) ---
    fiber_tone = nt.nodes.new("ShaderNodeMapRange")
    fiber_tone.location = (550, -140)
    fiber_tone.inputs["From Min"].default_value = 0.18
    fiber_tone.inputs["From Max"].default_value = 0.82
    fiber_tone.inputs["To Min"].default_value = 0.56
    fiber_tone.inputs["To Max"].default_value = 1.10
    nt.links.new(sep_det.outputs["Green"], fiber_tone.inputs["Value"])

    non_tendon = nt.nodes.new("ShaderNodeMath")
    non_tendon.operation = "SUBTRACT"
    non_tendon.location = (550, -340)
    non_tendon.inputs[0].default_value = 1.0
    nt.links.new(tendon_masked.outputs["Value"], non_tendon.inputs[1])

    fiber_gate = nt.nodes.new("ShaderNodeMath")
    fiber_gate.operation = "MULTIPLY"
    fiber_gate.location = (740, -260)
    nt.links.new(eff_detail.outputs["Value"], fiber_gate.inputs[0])
    nt.links.new(non_tendon.outputs["Value"], fiber_gate.inputs[1])

    fiber_masked = nt.nodes.new("ShaderNodeMix")
    fiber_masked.data_type = "FLOAT"
    fiber_masked.location = (920, -140)
    fiber_masked.inputs["A"].default_value = 1.0
    nt.links.new(fiber_gate.outputs["Value"], fiber_masked.inputs["Factor"])
    nt.links.new(fiber_tone.outputs["Result"], fiber_masked.inputs["B"])

    mult_fiber = nt.nodes.new("ShaderNodeMixRGB")
    mult_fiber.blend_type = "MULTIPLY"
    mult_fiber.label = "Directional muscle fiber striations"
    mult_fiber.location = (1100, 220)
    mult_fiber.inputs["Fac"].default_value = 0.88
    nt.links.new(mult_crease.outputs["Color"], mult_fiber.inputs[1])
    nt.links.new(fiber_masked.outputs["Result"], mult_fiber.inputs[2])

    # --- Paint Razor-Sharp Dark Charcoal Shorts Directly on Body Mesh (No separate 3D shorts!) ---
    shorts_col_mix = nt.nodes.new("ShaderNodeMixRGB")
    shorts_col_mix.label = "On-body matte charcoal shorts"
    shorts_col_mix.location = (1320, 220)
    shorts_col_mix.inputs[2].default_value = (0.032, 0.035, 0.041, 1.0)
    nt.links.new(shorts_toggle.outputs["Value"], shorts_col_mix.inputs["Fac"])
    nt.links.new(mult_fiber.outputs["Color"], shorts_col_mix.inputs[1])

    # --- Crisp Subtle Dark-Gray Silhouette Rim Contour (aligns with original pack graphic edge) ---
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.24
    lw.location = (1100, -380)
    rim_pow = nt.nodes.new("ShaderNodeMath")
    rim_pow.operation = "POWER"
    rim_pow.location = (1280, -380)
    rim_pow.inputs[1].default_value = 3.8
    nt.links.new(lw.outputs["Facing"], rim_pow.inputs[0])

    rim_tone = nt.nodes.new("ShaderNodeMapRange")
    rim_tone.location = (1460, -380)
    rim_tone.inputs["From Min"].default_value = 0.0
    rim_tone.inputs["From Max"].default_value = 1.0
    rim_tone.inputs["To Min"].default_value = 1.0
    rim_tone.inputs["To Max"].default_value = 0.42
    nt.links.new(rim_pow.outputs["Value"], rim_tone.inputs["Value"])

    mult_rim = nt.nodes.new("ShaderNodeMixRGB")
    mult_rim.blend_type = "MULTIPLY"
    mult_rim.label = "Crisp silhouette contour"
    mult_rim.location = (1620, 220)
    mult_rim.inputs["Fac"].default_value = 1.0
    nt.links.new(shorts_col_mix.outputs["Color"], mult_rim.inputs[1])
    nt.links.new(rim_tone.outputs["Result"], mult_rim.inputs[2])
    nt.links.new(mult_rim.outputs["Color"], bsdf.inputs["Base Color"])

    # --- Roughness: satin-matte skin modulated by crevices, matte fabric on shorts ---
    rough_skin = nt.nodes.new("ShaderNodeMapRange")
    rough_skin.location = (1280, -60)
    rough_skin.inputs["From Min"].default_value = 0.0
    rough_skin.inputs["From Max"].default_value = 1.0
    rough_skin.inputs["To Min"].default_value = 0.65
    rough_skin.inputs["To Max"].default_value = 0.42
    nt.links.new(crease_masked.outputs["Result"], rough_skin.inputs["Value"])

    rough_final = nt.nodes.new("ShaderNodeMix")
    rough_final.data_type = "FLOAT"
    rough_final.location = (1540, -60)
    rough_final.inputs["B"].default_value = 0.78  # Matte charcoal shorts fabric
    nt.links.new(shorts_toggle.outputs["Value"], rough_final.inputs["Factor"])
    nt.links.new(rough_skin.outputs["Result"], rough_final.inputs["A"])
    nt.links.new(rough_final.outputs["Result"], bsdf.inputs["Roughness"])

    # --- 2K Baked Tangent-Space Normal Map masked by eff_detail (clean head/wrists/hands/feet/shorts) ---
    norm_tex = nt.nodes.new("ShaderNodeTexImage")
    norm_tex.image = normal_img
    norm_tex.location = (1050, -600)

    norm_mix = nt.nodes.new("ShaderNodeMixRGB")
    norm_mix.location = (1350, -600)
    norm_mix.inputs[1].default_value = (0.5, 0.5, 1.0, 1.0)
    nt.links.new(eff_detail.outputs["Value"], norm_mix.inputs["Fac"])
    nt.links.new(norm_tex.outputs["Color"], norm_mix.inputs[2])

    norm_map = nt.nodes.new("ShaderNodeNormalMap")
    norm_map.space = "TANGENT"
    norm_map.inputs["Strength"].default_value = 1.12
    norm_map.location = (1620, -600)
    nt.links.new(norm_mix.outputs["Color"], norm_map.inputs["Color"])
    nt.links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def hex_to_linear(hex_col):
    srgb = [int(hex_col[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    return [(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in srgb]


def load_existing_bakes(preview_dir):
    def load_img(name):
        old = bpy.data.images.get(name)
        if old is not None:
            bpy.data.images.remove(old)
        img = bpy.data.images.load(str(preview_dir / f"{name}.png"))
        img.name = name
        img.colorspace_settings.name = "Non-Color"
        img.pack()
        return img

    normal_img = load_img("anatomy_normal_2k")
    detail_img = load_img("anatomy_detail_2k")
    mask_imgs = [load_img(f"anatomy_mask_pack_{i}") for i in range(6)]
    shorts_img = load_img("anatomy_shorts_2k")
    return normal_img, detail_img, mask_imgs, shorts_img


def update_whole_body_scene(skin, base, rig, joints, skin_mat):
    atlas_scene = bpy.data.scenes.get("Whole-body anatomy · comparison")
    if atlas_scene is None:
        return

    old_atlas = bpy.data.objects.get(ATLAS_OBJ)
    if old_atlas is not None:
        bpy.data.objects.remove(old_atlas, do_unlink=True)

    atlas_mesh = base.data.copy()
    atlas_mesh.name = f"{ATLAS_OBJ} • mesh"
    coords = np.empty(len(skin.data.vertices) * 3, dtype=np.float32)
    skin.data.vertices.foreach_get("co", coords)
    atlas_mesh.vertices.foreach_set("co", coords)
    for aname in ("Detail mask", "Arm gate"):
        vals = np.empty(len(skin.data.vertices), dtype=np.float32)
        skin.data.attributes[aname].data.foreach_get("value", vals)
        a_out = atlas_mesh.attributes.get(aname) or atlas_mesh.attributes.new(aname, "FLOAT", "POINT")
        a_out.data.foreach_set("value", vals)
    for p in atlas_mesh.polygons:
        p.use_smooth = True
    atlas_mesh.update()

    atlas_obj = bpy.data.objects.new(ATLAS_OBJ, atlas_mesh)
    atlas_scene.collection.objects.link(atlas_obj)
    atlas_obj.matrix_world = Matrix.Identity(4)

    old_amat = bpy.data.materials.get(ATLAS_MAT)
    if old_amat is not None:
        bpy.data.materials.remove(old_amat)
    gray_mat = skin_mat.copy()
    gray_mat.name = ATLAS_MAT
    for n in gray_mat.node_tree.nodes:
        if n.type == "MIX_RGB" and n.label in MUSCLES:
            n.inputs[0].links[0].from_node.inputs["To Max"].default_value = 0.0
    atlas_mesh.materials.clear()
    atlas_mesh.materials.append(gray_mat)


def aim_camera(cam, loc, target, lens=None):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    if lens is not None:
        cam.data.lens = lens


def tune_bench_scene_lighting_and_cameras(bench_scene, rig):
    # Raking directional studio lighting that carves crisp 3D shadow across 6-pack abs, chest & arms
    key = bpy.data.objects.get("Angled key · chest and arms")
    if key and key.type == "LIGHT":
        key.location = Vector((1.28, 0.58, 1.42))
        key.rotation_euler = (Vector((0.0, 0.24, 0.62)) - key.location).to_track_quat("-Z", "Y").to_euler()
        key.data.energy = 94.0
        key.data.size = 0.78
    fill = bpy.data.objects.get("Soft fill · legs")
    if fill and fill.type == "LIGHT":
        fill.data.energy = 24.0
    rim = bpy.data.objects.get("Cool edge · far arm")
    if rim and rim.type == "LIGHT":
        rim.data.energy = 112.0

    bench_scene.frame_set(1)
    bpy.context.view_layer.update()
    wrist_w = rig.matrix_world @ rig.pose.bones["wrist.L"].head
    elbow_w = rig.matrix_world @ rig.pose.bones["lowerarm01.L"].head
    grip_target = wrist_w.lerp(elbow_w, 0.14)
    grip_cam = bpy.data.objects.get("Grip review")
    if grip_cam and grip_cam.type == "CAMERA":
        aim_camera(grip_cam, grip_target + Vector((0.40, -0.40, 0.10)), grip_target, lens=90.0)


def render_previews(preview_dir, skin_mat):
    preview_dir.mkdir(parents=True, exist_ok=True)
    bench_scene = bpy.data.scenes["杠铃卧推 · ex_0025"]
    bpy.context.window.scene = bench_scene
    configure_cycles_gpu(bench_scene)
    bench_scene.render.resolution_percentage = 100
    bench_scene.render.image_settings.file_format = "PNG"
    bench_scene.render.image_settings.color_mode = "RGB"

    bench_scene.cycles.samples = 48
    bench_scene.camera = bpy.data.objects["Three-quarter · bench"]
    bench_scene.render.resolution_x = bench_scene.render.resolution_y = 1080
    bench_scene.frame_set(bench_scene.frame_start)
    bench_scene.render.filepath = str(preview_dir / "0025-lockout-1080.png")
    bpy.ops.render.render(write_still=True)

    bench_scene.frame_set(bench_scene["bottom_frame"])
    bench_scene.render.filepath = str(preview_dir / "0025-chest-1080.png")
    bpy.ops.render.render(write_still=True)

    bench_scene.frame_set(bench_scene.frame_start)
    bench_scene.camera = bpy.data.objects["Grip review"]
    bench_scene.render.resolution_x = bench_scene.render.resolution_y = 720
    bench_scene.cycles.samples = 32
    bench_scene.render.filepath = str(preview_dir / "0025-forearm-wrist-grip.png")
    bpy.ops.render.render(write_still=True)

    bench_scene.camera = bpy.data.objects["Three-quarter · bench"]

    atlas_scene = bpy.data.scenes.get("Whole-body anatomy · comparison")
    if atlas_scene is not None:
        bpy.context.window.scene = atlas_scene
        configure_cycles_gpu(atlas_scene)
        atlas_scene.cycles.samples = 32
        atlas_scene.render.resolution_x = 640
        atlas_scene.render.resolution_y = 920
        atlas_scene.render.image_settings.file_format = "PNG"
        atlas_scene.render.image_settings.color_mode = "RGB"

        cam = atlas_scene.camera
        if cam is None:
            cam_d = bpy.data.cameras.new("AtlasCam")
            cam_d.lens = 75
            cam = bpy.data.objects.new("AtlasCam", cam_d)
            atlas_scene.collection.objects.link(cam)
            atlas_scene.camera = cam

        angles = {
            "front": (0.16, -3.55, 1.02),
            "side": (3.55, -0.35, 1.02),
            "rear": (-0.50, 3.55, 1.02),
            "rear-side": (2.85, 2.20, 1.02),
        }
        atlas_obj = bpy.data.objects[ATLAS_OBJ]
        gray_mat = bpy.data.materials[ATLAS_MAT]

        atlas_obj.data.materials[0] = gray_mat
        for label, loc in angles.items():
            aim_camera(cam, loc, (0.0, 0.0, 0.93), lens=72.0)
            atlas_scene.render.filepath = str(preview_dir / f"body-surface-{label}.png")
            bpy.ops.render.render(write_still=True)

        # 17-muscle color atlas renders: toggle on-body shorts OFF so glutes & adductors are 100% visible!
        color_mat = gray_mat.copy()
        color_mat.name = "__Temp_Atlas_Color__"
        for n in color_mat.node_tree.nodes:
            if n.label == "Shorts strength":
                n.inputs[1].default_value = 0.0
        for idx, name in enumerate(MUSCLES):
            for n in color_mat.node_tree.nodes:
                if n.type == "MIX_RGB" and n.label == name:
                    n.inputs[0].links[0].from_node.inputs["To Max"].default_value = 1.0
                    n.inputs[2].default_value = (*hex_to_linear(ATLAS_HEX[idx]), 1.0)
                    break
        atlas_obj.data.materials[0] = color_mat
        for label, loc in angles.items():
            aim_camera(cam, loc, (0.0, 0.0, 0.93), lens=72.0)
            atlas_scene.render.filepath = str(preview_dir / f"body-map-{label}.png")
            bpy.ops.render.render(write_still=True)

        atlas_obj.data.materials[0] = gray_mat
        bpy.data.materials.remove(color_mat)

    bpy.context.window.scene = bench_scene


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diego", required=True, type=Path)
    parser.add_argument("--save", required=True, type=Path)
    parser.add_argument("--preview", required=True, type=Path)
    parser.add_argument("--reuse-bakes", action="store_true")
    parser.add_argument("--skip-previews", action="store_true")
    args = parser.parse_args(argv)

    preview_dir = args.preview.resolve()
    preview_dir.mkdir(parents=True, exist_ok=True)

    bench_scene = bpy.data.scenes["杠铃卧推 · ex_0025"]
    bpy.context.window.scene = bench_scene

    rig = bpy.data.objects[RIG_OBJ]
    skin = bpy.data.objects[BODY_OBJ]
    base = bpy.data.objects[BASE_OBJ]
    joints = rest_joints(rig)

    print("1/5 Shaping muscular athletic body & removing separate 3D shorts...")
    shape_athletic_body(skin, base, rig, joints)
    remove_separate_shorts()

    print("2/5 Tightening closed barbell grip (all 4 fingers + thumb wrapped firmly around bar)...")
    tighten_bench_grip(bench_scene, rig)

    if args.reuse_bakes:
        print("3/5 Loading existing 2K baked maps from preview directory...")
        normal_img, detail_img, mask_imgs, shorts_img = load_existing_bakes(preview_dir)
    else:
        print("3/5 Baking 2K normal, crease/fiber/tendon pack, 2K UV shorts mask & 1K 17-muscle masks...")
        normal_img, detail_img, mask_imgs, shorts_img = bake_diego_anatomy(skin, base, args.diego.resolve(), joints, preview_dir)

    print("4/5 Building high-contrast Hevy/original-pack skin shader & updating scenes...")
    weights = catalog_weights(bench_scene["exercise_key"])
    skin_mat = build_hevy_skin_material(normal_img, detail_img, mask_imgs, shorts_img, weights)
    skin.data.materials.clear()
    skin.data.materials.append(skin_mat)
    skin.hide_render = False
    base.hide_render = True
    for hidden_name in ("A • Diego surface muscles", "A • normal face and clothing"):
        ho = bpy.data.objects.get(hidden_name)
        if ho:
            ho.hide_render = True

    update_whole_body_scene(skin, base, rig, joints, skin_mat)
    tune_bench_scene_lighting_and_cameras(bench_scene, rig)

    bpy.data.orphans_purge(do_recursive=True)
    print("5/5 Saving upgraded scene...")
    bpy.ops.wm.save_as_mainfile(filepath=str(args.save.resolve()))

    if not args.skip_previews:
        print("Rendering visual previews...")
        render_previews(preview_dir, skin_mat)
    print("DONE!")


if __name__ == "__main__":
    main()
