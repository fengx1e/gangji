"""Reusable full-body IK, character loader, studio lighting, and GIF export engine
for batch exercise-art generation based on our finalized V6 character & hand_grip.py.
"""

from math import acos, cos, pi, radians, sin, sqrt
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
DISPLAY_DIR = HERE.parent / "display"
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(DISPLAY_DIR))

from hand_grip import apply_anatomical_grip, solve_stacked_wrist_for_handle, wrist_transform_for_handle  # noqa: E402
from render import MUSCLES, catalog_weights  # noqa: E402
from render_bench import PALETTE, apply_weights  # noqa: E402

BASE_BLEND = DISPLAY_DIR / "ex_0025-display.blend"
BODY_OBJ = "C • Continuous skin with sculpted muscle definition"
RIG_OBJ = "Mannequin · rig"
SKIN_MAT = "Matte gray skin / catalog muscle weights"

# Relaxed free-hand pose (for off-hand in single-arm exercises like ex_0192)
RELAXED_HAND_L = {
    "metacarpal1": (0.0, 0.0, 0.0),
    "metacarpal2": (0.0, 0.0, 0.0),
    "metacarpal3": (1.0, 0.0, 0.0),
    "metacarpal4": (2.0, 0.0, 0.0),
    "finger2-1": (16.0, 0.0, -2.0), "finger2-2": (24.0, 0.0, 0.0), "finger2-3": (14.0, 0.0, 0.0),
    "finger3-1": (20.0, 0.0, 0.0),  "finger3-2": (28.0, 0.0, 0.0), "finger3-3": (16.0, 0.0, 0.0),
    "finger4-1": (24.0, 0.0, 1.0),  "finger4-2": (30.0, 0.0, 0.0), "finger4-3": (18.0, 0.0, 0.0),
    "finger5-1": (28.0, 0.0, 2.0),  "finger5-2": (32.0, 0.0, 0.0), "finger5-3": (18.0, 0.0, 0.0),
    "finger1-1": (8.0, 12.0, 14.0), "finger1-2": (12.0, 0.0, 0.0), "finger1-3": (10.0, 0.0, 0.0),
}


def ease_cycle(frame, total_frames=24):
    """Smooth 0 -> 1 -> 0 cosine rep cycle across frames 1..total_frames (exact loop at frame 1)."""
    t = (frame - 1) / float(total_frames)
    return 0.5 * (1.0 - cos(2.0 * pi * t))


def lerp(a, b, t):
    return a + (b - a) * t


def configure_cycles_gpu(scene, samples=24):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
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


def solve_two_bone_ik(root, target, len1, len2, pole_hint):
    """Exact analytic 2-bone IK returning mid-joint (elbow or knee) in world space."""
    delta = target - root
    dist = delta.length
    min_d = abs(len1 - len2) + 0.002
    max_d = (len1 + len2) - 0.002
    if dist < 1e-6:
        axis = Vector((0.0, 0.0, -1.0))
        dist = min_d
    else:
        axis = delta / dist
        dist = max(min_d, min(max_d, dist))
    cos_a = max(-1.0, min(1.0, (len1 * len1 + dist * dist - len2 * len2) / (2.0 * len1 * dist)))
    along = len1 * cos_a
    perp_len = sqrt(max(0.0, len1 * len1 - along * along))
    bend = pole_hint - axis * pole_hint.dot(axis)
    if bend.length < 1e-6:
        bend = axis.orthogonal()
    bend.normalize()
    return root + axis * along + bend * perp_len


def load_clean_character(exercise_key, total_frames=36, side="both", weights_override=None):
    """Open finalized V6+P0/P3 character blend, strip bench props & old bench animation,
    reset rig to clean standing upright pose (facing -Y, feet on Z=0), and apply catalog muscle weights.
    """
    bpy.ops.wm.open_mainfile(filepath=str(BASE_BLEND))
    scene = bpy.data.scenes["杠铃卧推 · ex_0025"]
    bpy.context.window.scene = scene

    # Remove secondary atlas scene to keep memory lean
    for sc in list(bpy.data.scenes):
        if sc != scene:
            bpy.data.scenes.remove(sc)

    keep_prefixes = (
        BODY_OBJ,
        RIG_OBJ,
        "Head · eyes",
        "Head · eyebrows",
        "Head · short hair",
        "Seamless studio floor",
    )
    for obj in list(bpy.data.objects):
        if obj.name in keep_prefixes:
            continue
        if obj.type in ("LIGHT", "CAMERA") and obj.name in (
            "Angled key · chest and arms",
            "Soft fill · legs",
            "Cool edge · far arm",
            "Three-quarter · bench",
        ):
            continue
        bpy.data.objects.remove(obj, do_unlink=True)

    rig = bpy.data.objects[RIG_OBJ]
    skin = bpy.data.objects[BODY_OBJ]

    # Clear old bench animation & shape-key animation
    if rig.animation_data:
        rig.animation_data_clear()
    if skin.data.shape_keys and skin.data.shape_keys.animation_data:
        skin.data.shape_keys.animation_data_clear()
    if skin.data.shape_keys:
        for kb in skin.data.shape_keys.key_blocks:
            kb.value = 0.0

    # Reset rig to identity world transform (standing upright, facing -Y, feet on Z=0)
    rig.matrix_world = Matrix.Identity(4)
    rig.location = (0.0, 0.0, 0.0)
    rig.rotation_mode = "XYZ"
    rig.rotation_euler = (0.0, 0.0, 0.0)
    rig.scale = (1.0, 1.0, 1.0)
    for pb in rig.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.scale = (1.0, 1.0, 1.0)

    skin.hide_render = False
    skin.hide_viewport = False
    for mod in skin.modifiers:
        if mod.type == "ARMATURE":
            mod.use_deform_preserve_volume = True

    # Apply catalog (or exercise-specific refined) muscle weights with P3 side gating
    mat = bpy.data.materials[SKIN_MAT]
    weights = dict(weights_override) if weights_override is not None else catalog_weights(exercise_key)
    apply_weights(mat, weights, side=side)

    # Configure studio floor & pure white world background
    floor = bpy.data.objects["Seamless studio floor"]
    floor.location = (0.0, 0.0, 0.0)
    floor.scale = (8.0, 8.0, 1.0)

    scene.name = f"Exercise · {exercise_key}"
    scene["exercise_key"] = exercise_key
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.render.fps = 20
    scene.cycles.use_animated_seed = False
    scene.cycles.seed = 42
    scene.camera = bpy.data.objects["Three-quarter · bench"]
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.0

    bpy.context.view_layer.update()
    return scene, rig, skin


def aim_object(obj, loc, target):
    obj.location = Vector(loc)
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def setup_camera_and_lights(
    scene,
    cam_loc,
    cam_target,
    lens=55.0,
    key_offset=(1.6, -1.5, 2.5),
    key_energy=145.0,
    check_cam_loc=None,
    check_cam_target=None,
    check_lens=50.0,
):
    cam = scene.camera
    cam.data.lens = lens
    cam.data.clip_start = 0.05
    cam.data.clip_end = 50.0
    aim_object(cam, cam_loc, cam_target)

    # Save main & check camera definitions for Section III 6-still QA rendering
    scene["main_cam_loc"] = list(cam_loc)
    scene["main_cam_tgt"] = list(cam_target)
    scene["main_cam_lens"] = float(lens)
    if check_cam_loc is None:
        # Default orthogonal check camera rotated ~60 deg around target
        v = Vector(cam_loc) - Vector(cam_target)
        rot = Euler((0.0, 0.0, radians(-58.0)), "XYZ").to_matrix()
        check_cam_loc = tuple(Vector(cam_target) + rot @ v)
    scene["chk_cam_loc"] = list(check_cam_loc)
    scene["chk_cam_tgt"] = list(check_cam_target if check_cam_target is not None else cam_target)
    scene["chk_cam_lens"] = float(check_lens)

    tgt = Vector(cam_target)
    key = bpy.data.objects["Angled key · chest and arms"]
    aim_object(key, tgt + Vector(key_offset), tgt)
    key.data.energy = key_energy
    key.data.size = 1.4

    fill = bpy.data.objects["Soft fill · legs"]
    aim_object(fill, tgt + Vector((-key_offset[0] * 0.9, key_offset[1] * 0.9, 1.8)), tgt)
    fill.data.energy = 42.0
    fill.data.size = 2.4

    rim = bpy.data.objects["Cool edge · far arm"]
    aim_object(rim, tgt + Vector((-key_offset[0] * 0.6, -key_offset[1] * 1.2, 2.2)), tgt)
    rim.data.energy = 115.0
    rim.data.size = 1.6


def set_bone_world_matrix(rig, bname, target_world_4x4):
    """Set pose bone's local transform so `rig.matrix_world @ pb.matrix == target_world_4x4`."""
    pb = rig.pose.bones[bname]
    obj_mat = rig.matrix_world.inverted() @ target_world_4x4
    pb.matrix = obj_mat


def _set_limb_segment_slerp(rig, bnames, start_world, end_world, rot0_world, rot1_world, blend0=0.0, blend1=1.0):
    """Orient a 2-part deform segment (e.g. upperarm01+02, lowerarm01+02) along start_world -> end_world
    while smoothly distributing axial twist between rot0_world (proximal) and rot1_world (distal).
    """
    rig_inv = rig.matrix_world.inverted()
    rig_rot = rig.matrix_world.to_3x3()
    rig_rot_inv = rig_rot.inverted()
    start_obj = rig_inv @ start_world
    end_obj = rig_inv @ end_world

    b0 = rig.data.bones[bnames[0]]
    b_last = rig.data.bones[bnames[-1]]
    rest_start = b0.head_local.copy()
    rest_end = b_last.tail_local.copy()
    rest_vec = (rest_end - rest_start).normalized()
    goal_vec = (end_obj - start_obj).normalized()

    def _align_rot(ref_rot_w):
        ref_obj = rig_rot_inv @ ref_rot_w
        ref_dir = (ref_obj @ rest_vec).normalized()
        return (ref_dir.rotation_difference(goal_vec).to_matrix() @ ref_obj).to_quaternion()

    q0 = _align_rot(rot0_world)
    q1 = _align_rot(rot1_world)
    if q0.dot(q1) < 0.0:
        q1 = -q1

    blends = (blend0, blend1) if len(bnames) == 2 else tuple(
        lerp(blend0, blend1, i / max(1, len(bnames) - 1)) for i in range(len(bnames))
    )
    # Use mid-rotation for bone head placement along the segment line
    mid_rot = q0.slerp(q1, 0.5).to_matrix()
    for bname, alpha in zip(bnames, blends):
        bone = rig.data.bones[bname]
        pb = rig.pose.bones[bname]
        seg_rot_obj = q0.slerp(q1, alpha).to_matrix()
        m = (seg_rot_obj @ bone.matrix_local.to_3x3()).to_4x4()
        m.translation = start_obj + mid_rot @ (bone.head_local - rest_start)
        pb.matrix = m
        bpy.context.view_layer.update()


class BodyPoser:
    """High-level per-frame full-body poser operating in world space (Z-up, facing -Y by default)."""

    def __init__(self, rig):
        self.rig = rig
        self.bones = rig.data.bones
        self.pose = rig.pose.bones
        # Cache rest bone lengths
        self.upper_arm_len = (self.bones["lowerarm01.L"].head_local - self.bones["upperarm01.L"].head_local).length
        self.lower_arm_len = (self.bones["wrist.L"].head_local - self.bones["lowerarm01.L"].head_local).length
        self.upper_leg_len = (self.bones["lowerleg01.L"].head_local - self.bones["upperleg01.L"].head_local).length
        self.lower_leg_len = (self.bones["foot.L"].head_local - self.bones["lowerleg01.L"].head_local).length

    def reset_pose(self):
        self.rig.location = (0.0, 0.0, 0.0)
        self.rig.rotation_euler = (0.0, 0.0, 0.0)
        for pb in self.pose:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        bpy.context.view_layer.update()

    def set_pelvis(self, pelvis_world, pitch_deg=0.0, yaw_deg=0.0, roll_deg=0.0):
        """Place the character's hip-center (`root` head at rest (0, 0.061, 0.904)) at `pelvis_world`
        with world Euler pitch (X: + leans forward toward -Y, - leans back toward +Y), yaw (Z), roll (Y).
        """
        rest_root = self.bones["root"].head_local.copy()
        rot = Euler((radians(pitch_deg), radians(roll_deg), radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
        self.rig.matrix_world = Matrix.Translation(Vector(pelvis_world)) @ rot @ Matrix.Translation(-rest_root)
        bpy.context.view_layer.update()

    def set_spine(self, flex_x_deg=0.0, twist_z_deg=0.0, side_y_deg=0.0, head_pitch_deg=0.0, head_yaw_deg=0.0):
        """Distribute natural spine flexion (+ bends forward toward -Y, - arches back) and head look."""
        weights = (("spine05", 0.18), ("spine04", 0.22), ("spine03", 0.22), ("spine02", 0.20), ("spine01", 0.18))
        for bname, w in weights:
            pb = self.pose[bname]
            pb.rotation_quaternion = Euler(
                (radians(flex_x_deg * w), radians(twist_z_deg * w), radians(side_y_deg * w)),
                "XYZ",
            ).to_quaternion()
        # Neck & head counter-pitch so gaze stays level unless overridden
        for bname, w in (("neck01", 0.20), ("neck02", 0.25), ("neck03", 0.25), ("head", 0.30)):
            pb = self.pose[bname]
            pb.rotation_quaternion = Euler(
                (radians(head_pitch_deg * w), radians(head_yaw_deg * w), 0.0),
                "XYZ",
            ).to_quaternion()
        bpy.context.view_layer.update()

    def set_clavicle(self, side, lift_deg=0.0, forward_deg=0.0):
        """Subtle shoulder elevation/protraction for overhead presses, pulldowns, and flyes."""
        sign = 1.0 if side == "L" else -1.0
        pb = self.pose[f"clavicle.{side}"]
        # On MPFB clavicle.L, local +Z lifts shoulder up, local +Y/X protracts forward
        pb.rotation_quaternion = Euler(
            (radians(forward_deg * 0.5), radians(0.0), radians(lift_deg * sign)),
            "XYZ",
        ).to_quaternion()
        bpy.context.view_layer.update()

    def bone_world_head(self, bname):
        return self.rig.matrix_world @ self.pose[bname].head

    def pose_leg(self, side, ankle_world, knee_pole_dir_world, foot_forward_world=None, foot_up_world=Vector((0.0, 0.0, 1.0))):
        """Solve 2-bone leg IK and orient foot cleanly flat (or pointed).
        `knee_pole_dir_world` MUST be a direction vector (e.g. (0, -1, 0) for knees forward), NOT a point.
        """
        hip_w = self.bone_world_head(f"upperleg01.{side}")
        ankle_w = Vector(ankle_world)
        pole_dir = Vector(knee_pole_dir_world).normalized()
        max_r = (self.upper_leg_len + self.lower_leg_len) * 0.996
        if (ankle_w - hip_w).length > max_r:
            ankle_w = hip_w + (ankle_w - hip_w).normalized() * max_r
        knee_w = solve_two_bone_ik(hip_w, ankle_w, self.upper_leg_len, self.lower_leg_len, pole_dir)

        # Construct proper SO(3) (det=+1) thigh rotation from hip->knee and knee_pole_dir_world.
        # In rest pose: +X = character Left, +Y = Back (-front), +Z = Up (-thigh_dir).
        thigh_dir = (knee_w - hip_w).normalized()
        up_t = -thigh_dir
        front_t = pole_dir - thigh_dir * pole_dir.dot(thigh_dir)
        if front_t.length < 1e-5:
            front_t = Vector((0.0, -1.0, 0.0))
        front_t.normalize()
        back_t = -front_t
        left_t = back_t.cross(up_t).normalized()
        back_t = up_t.cross(left_t).normalized()
        rot_t = Matrix((left_t, back_t, up_t)).transposed()
        _set_limb_segment_slerp(self.rig, (f"upperleg01.{side}", f"upperleg02.{side}"), hip_w, knee_w, rot_t, rot_t)

        # Proper SO(3) shin rotation: front of shin aligns with front_t projected perpendicular to shin_dir
        shin_dir = (ankle_w - knee_w).normalized()
        up_s = -shin_dir
        front_s = front_t - shin_dir * front_t.dot(shin_dir)
        if front_s.length < 1e-5:
            front_s = Vector((0.0, -1.0, 0.0))
        front_s.normalize()
        back_s = -front_s
        left_s = back_s.cross(up_s).normalized()
        back_s = up_s.cross(left_s).normalized()
        rot_s = Matrix((left_s, back_s, up_s)).transposed()
        _set_limb_segment_slerp(self.rig, (f"lowerleg01.{side}", f"lowerleg02.{side}"), knee_w, ankle_w, rot_s, rot_s)

        # Orient foot cleanly (proper SO(3): +X = Left, +Y = -forward, +Z = Up)
        f_fwd = Vector(foot_forward_world) if foot_forward_world is not None else front_s
        f_up = Vector(foot_up_world).normalized()
        f_fwd = f_fwd - f_up * f_fwd.dot(f_up)
        if f_fwd.length < 1e-5:
            f_fwd = Vector((0.0, -1.0, 0.0))
        f_fwd.normalize()
        f_back = -f_fwd
        f_left = f_back.cross(f_up).normalized()
        f_back = f_up.cross(f_left).normalized()
        foot_world_rot = Matrix((f_left, f_back, f_up)).transposed()
        foot_bone = self.bones[f"foot.{side}"]
        pb_foot = self.pose[f"foot.{side}"]
        foot_obj_rot = self.rig.matrix_world.to_3x3().inverted() @ foot_world_rot
        fm = (foot_obj_rot @ foot_bone.matrix_local.to_3x3()).to_4x4()
        fm.translation = self.rig.matrix_world.inverted() @ ankle_w
        pb_foot.matrix = fm
        bpy.context.view_layer.update()
        return knee_w, ankle_w

    def pose_arm_grip(
        self,
        side,
        handle_world,
        handle_outward_axis_world,
        elbow_pole_world,
        palm_face_world=None,
        bar_radius=0.0155,
        palm_thickness=0.0175,
        stacked_wrist=True,
        wrist_extension_deg=2.0,
        ulnar_tilt_deg=0.0,
        style="closed",
    ):
        """Solve 2-bone arm IK + reusable stacked-wrist anatomical grip from hand_grip.py."""
        sh_w = self.bone_world_head(f"upperarm01.{side}")
        handle_w = Vector(handle_world)
        u_w = Vector(handle_outward_axis_world).normalized()
        pole_w = Vector(elbow_pole_world)
        init_palm = Vector(palm_face_world).normalized() if palm_face_world is not None else Vector((0.0, -1.0, 0.0))

        if stacked_wrist:
            wrist_w, elbow_w, wrist_local_to_world = solve_stacked_wrist_for_handle(
                self.rig,
                side,
                shoulder_world=sh_w,
                upper_len=self.upper_arm_len,
                lower_len=self.lower_arm_len,
                handle_center_world=handle_w,
                handle_outward_axis_world=u_w,
                elbow_pole_world=pole_w,
                solve_joint_fn=solve_two_bone_ik,
                initial_palm_face_world=init_palm,
                bar_radius=bar_radius,
                palm_thickness=palm_thickness,
                wrist_extension_deg=wrist_extension_deg,
                ulnar_tilt_deg=ulnar_tilt_deg,
            )
        else:
            wrist_w, wrist_local_to_world = wrist_transform_for_handle(
                self.rig,
                side,
                handle_center_world=handle_w,
                handle_outward_axis_world=u_w,
                palm_face_dir_world=init_palm,
                bar_radius=bar_radius,
                palm_thickness=palm_thickness,
                ulnar_tilt_deg=ulnar_tilt_deg,
            )
            max_r = (self.upper_arm_len + self.lower_arm_len) * 0.993
            if (wrist_w - sh_w).length > max_r:
                wrist_w = sh_w + (wrist_w - sh_w).normalized() * max_r
            elbow_w = solve_two_bone_ik(sh_w, wrist_w, self.upper_arm_len, self.lower_arm_len, pole_w)

        self._orient_arm_segments(side, sh_w, elbow_w, wrist_w, pole_w, wrist_local_to_world)
        apply_anatomical_grip(self.rig, side, bar_radius=bar_radius, style=style)
        bpy.context.view_layer.update()
        return elbow_w, wrist_w

    def _orient_arm_segments(self, side, sh_w, elbow_w, wrist_w, pole_w, wrist_local_to_world):
        """Anatomical dual-bone twist distribution across upperarm01/02 and lowerarm01/02
        (zero shoulder pinch, zero elbow candy-wrapper, zero wrist twist!).
        """
        rig_rot = self.rig.matrix_world.to_3x3()
        rig_inv = self.rig.matrix_world.inverted()
        sh_rest = self.bones[f"upperarm01.{side}"].head_local.copy()
        el_rest = self.bones[f"lowerarm01.{side}"].head_local.copy()
        wr_rest = self.bones[f"wrist.{side}"].head_local.copy()
        wr_rest_rot = self.bones[f"wrist.{side}"].matrix_local.to_3x3()

        u_rest = (el_rest - sh_rest).normalized()
        f_rest = (wr_rest - el_rest).normalized()
        # In rest pose, biceps/elbow-flexion direction is the component of f_rest perpendicular to u_rest
        biceps_rest = (f_rest - u_rest * f_rest.dot(u_rest)).normalized()
        lat_rest = u_rest.cross(biceps_rest).normalized()
        rest_basis = Matrix((u_rest, biceps_rest, lat_rest)).transposed()

        u_dir_obj = (rig_inv @ elbow_w - rig_inv @ sh_w).normalized()
        f_dir_obj = (rig_inv @ wrist_w - rig_inv @ elbow_w).normalized()
        pole_obj = (rig_rot.inverted() @ Vector(pole_w)).normalized()

        # Target biceps direction points toward forearm (or opposite elbow pole when arm is nearly straight)
        flex_comp = f_dir_obj - u_dir_obj * f_dir_obj.dot(u_dir_obj)
        pole_comp = -(pole_obj - u_dir_obj * pole_obj.dot(u_dir_obj))
        if pole_comp.length > 1e-5:
            pole_comp.normalize()
        else:
            pole_comp = u_dir_obj.orthogonal().normalized()
        bend_sin = flex_comp.length
        if bend_sin > 0.12:
            flex_n = flex_comp / bend_sin
            w_flex = min(1.0, (bend_sin - 0.12) / 0.28)
            biceps_tgt = (flex_n * w_flex + pole_comp * (1.0 - w_flex))
            biceps_tgt = (biceps_tgt - u_dir_obj * biceps_tgt.dot(u_dir_obj)).normalized()
        else:
            biceps_tgt = pole_comp

        lat_tgt = u_dir_obj.cross(biceps_tgt).normalized()
        tgt_basis = Matrix((u_dir_obj, biceps_tgt, lat_tgt)).transposed()
        upper_hinge_obj = tgt_basis @ rest_basis.transposed()
        upper_swing_obj = u_rest.rotation_difference(u_dir_obj).to_matrix()

        # Distribute humerus axial roll smoothly: upperarm01 = 45% toward hinge, upperarm02 = 100% hinge
        _set_limb_segment_slerp(
            self.rig,
            (f"upperarm01.{side}", f"upperarm02.{side}"),
            sh_w, elbow_w,
            rig_rot @ upper_swing_obj,
            rig_rot @ upper_hinge_obj,
            blend0=0.45, blend1=1.0,
        )

        # Forearm: proximal ulna (lowerarm01) continues elbow hinge cleanly; distal radius (lowerarm02) twists into wrist!
        f_after_hinge = (upper_hinge_obj @ f_rest).normalized()
        fore_hinge_obj = f_after_hinge.rotation_difference(f_dir_obj).to_matrix() @ upper_hinge_obj

        hand_world_rot = wrist_local_to_world @ wr_rest_rot.transposed()
        hand_obj_rot = rig_rot.inverted() @ hand_world_rot
        f_hand_dir = (hand_obj_rot @ f_rest).normalized()
        fore_hand_obj = f_hand_dir.rotation_difference(f_dir_obj).to_matrix() @ hand_obj_rot

        _set_limb_segment_slerp(
            self.rig,
            (f"lowerarm01.{side}", f"lowerarm02.{side}"),
            elbow_w, wrist_w,
            rig_rot @ fore_hinge_obj,
            rig_rot @ fore_hand_obj,
            blend0=0.22, blend1=0.82,
        )

        # Place wrist exactly at wrist_w with wrist_local_to_world
        wm = (rig_rot.inverted() @ wrist_local_to_world).to_4x4()
        wm.translation = rig_inv @ wrist_w
        self.pose[f"wrist.{side}"].matrix = wm
        bpy.context.view_layer.update()

    def pose_arm_relaxed(self, side, wrist_world, elbow_pole_world, palm_face_world=None):
        """Pose a free non-gripping arm (e.g., resting naturally on hip/waist during single-arm lateral raise)."""
        sign = 1.0 if side == "L" else -1.0
        sh_w = self.bone_world_head(f"upperarm01.{side}")
        wr_w = Vector(wrist_world)
        max_r = (self.upper_arm_len + self.lower_arm_len) * 0.993
        if (wr_w - sh_w).length > max_r:
            wr_w = sh_w + (wr_w - sh_w).normalized() * max_r
        el_w = solve_two_bone_ik(sh_w, wr_w, self.upper_arm_len, self.lower_arm_len, Vector(elbow_pole_world))

        # Palm faces inward toward hip/thigh by default; stack wrist naturally along forearm!
        fore_dir = (wr_w - el_w).normalized()
        palm_in = Vector(palm_face_world).normalized() if palm_face_world is not None else Vector((-sign, 0.0, 0.0))
        palm_in = (palm_in - fore_dir * palm_in.dot(fore_dir))
        if palm_in.length < 1e-5:
            palm_in = Vector((-sign, 0.0, 0.0))
        palm_in.normalize()
        # Index -> pinky axis: perpendicular to forearm and palm_in, thumb pointing forward (-Y)
        u_out = (fore_dir.cross(palm_in) * sign).normalized()
        _, wrist_local_to_world = wrist_transform_for_handle(
            self.rig, side, wr_w, u_out, palm_in, bar_radius=0.0, palm_thickness=0.0
        )
        self._orient_arm_segments(side, sh_w, el_w, wr_w, Vector(elbow_pole_world), wrist_local_to_world)

        for prefix, (rx, ry, rz) in RELAXED_HAND_L.items():
            pb = self.pose.get(f"{prefix}.{side}")
            if pb:
                pb.location = (0.0, 0.0, 0.0)
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = Euler((radians(rx), radians(ry * sign), radians(rz * sign)), "XYZ").to_quaternion()
        bpy.context.view_layer.update()
        return el_w, wr_w

    def keyframe_all(self, frame):
        """Insert keyframes for rig root and all posed bones at `frame`."""
        self.rig.keyframe_insert("location", frame=frame)
        self.rig.keyframe_insert("rotation_euler", frame=frame)
        for pb in self.pose:
            pb.keyframe_insert("rotation_quaternion", frame=frame, group=pb.name)
            pb.keyframe_insert("location", frame=frame, group=pb.name)


def encode_compact_gif(ffmpeg, frame_dir, output_gif, fps=20, target_bytes=340_000):
    """Encode crisp 360x360 >=20fps looping GIF targeting ~220-340 KB with fixed denoising seed (zero flicker)."""
    candidate = frame_dir / "cand.gif"
    best = frame_dir / "best.gif"
    for colors, dither in ((96, "bayer:bayer_scale=4"), (80, "bayer:bayer_scale=5"), (64, "bayer:bayer_scale=5"), (56, "none")):
        flt = (
            f"split[g][c];[c]palettegen=stats_mode=diff:max_colors={colors}[p];"
            f"[g][p]paletteuse=dither={dither}:diff_mode=rectangle"
        )
        subprocess.run(
            [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-framerate", str(fps),
                "-i", str(frame_dir / "frame-%04d.png"),
                "-filter_complex_threads", "1",
                "-filter_complex", flt,
                "-loop", "0", str(candidate),
            ],
            check=True,
        )
        if not best.exists() or candidate.stat().st_size < best.stat().st_size:
            candidate.replace(best)
        if best.stat().st_size <= target_bytes:
            break
    best.replace(output_gif)


def render_exercise_outputs(scene, exercise_key, out_dir, stills_only=False, still_px=512, gif_samples=20, six_stills=True):
    """Render Section III 6 QA stills (Start/Mid/Peak x Main+Check cameras), and optionally full >=20fps 360x360 GIF."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    num = exercise_key.removeprefix("ex_")

    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.cycles.use_animated_seed = False
    scene.cycles.seed = 42

    total = scene.frame_end - scene.frame_start + 1
    fr_start = scene.frame_start
    fr_mid = scene.frame_start + total // 4
    fr_peak = scene.frame_start + total // 2

    configure_cycles_gpu(scene, samples=32 if stills_only else 32)
    scene.render.resolution_x = scene.render.resolution_y = still_px

    cam = scene.camera
    main_loc = list(scene.get("main_cam_loc", cam.location[:]))
    main_tgt = list(scene.get("main_cam_tgt", (0.0, 0.0, 0.9)))
    main_lens = float(scene.get("main_cam_lens", cam.data.lens))

    # 1. Main camera stills (Start, Mid, Peak) + canonical `<num>-start.png` / `<num>-peak.png`
    cam.data.lens = main_lens
    aim_object(cam, main_loc, main_tgt)
    for tag, fr in (("start", fr_start), ("mid", fr_mid), ("peak", fr_peak)):
        scene.frame_set(fr)
        p = out_dir / f"{num}-{tag}.png"
        scene.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)

    # 2. Orthogonal check camera stills (Start, Mid, Peak) -> 6 QA stills total!
    if six_stills and "chk_cam_loc" in scene:
        cam.data.lens = float(scene["chk_cam_lens"])
        aim_object(cam, list(scene["chk_cam_loc"]), list(scene["chk_cam_tgt"]))
        for tag, fr in (("start", fr_start), ("mid", fr_mid), ("peak", fr_peak)):
            scene.frame_set(fr)
            scene.render.filepath = str(out_dir / f"{num}-chk-{tag}.png")
            bpy.ops.render.render(write_still=True)
        # Restore main camera for GIF render!
        cam.data.lens = main_lens
        aim_object(cam, main_loc, main_tgt)

    if stills_only:
        return None

    # 3. Full 360x360 >=20fps flicker-free GIF animation
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH")
    configure_cycles_gpu(scene, samples=gif_samples)
    scene.render.resolution_x = scene.render.resolution_y = 360
    gif_path = out_dir / f"{num}.gif"
    with TemporaryDirectory(prefix=f".gif-{num}-", dir=out_dir) as tmp:
        scratch = Path(tmp)
        for fr in range(scene.frame_start, scene.frame_end + 1):
            scene.frame_set(fr)
            scene.render.filepath = str(scratch / f"frame-{fr:04d}.png")
            bpy.ops.render.render(write_still=True)
        encode_compact_gif(ffmpeg, scratch, gif_path, fps=scene.render.fps)
    return gif_path
