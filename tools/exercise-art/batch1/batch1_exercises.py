"""Batch 1 exercise choreography & CLI builder for the user's 18 weekly training exercises.

Run inside Blender:
    blender -b --factory-startup --python-exit-code 1 \
        --python tools/exercise-art/batch1/batch1_exercises.py -- \
        --group cable --out D:/Documents/ChatGPT/exercise-art-preview/batch1 --stills-only
"""

import argparse
from math import cos, pi, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from props import (  # noqa: E402
    PropFactory,
    make_cable_tower,
    make_chest_press_frame,
    make_d_handle,
    make_dumbbell,
    make_hip_machine,
    make_incline_bench,
    make_lat_pulldown_machine,
    make_leg_extension_machine,
    make_lever_press_frame,
    make_pec_deck_frame,
    make_plate_loaded_shoulder_press,
    make_preacher_curl_machine,
    make_pro_lat_bar,
    make_prone_leg_curl_machine,
    make_rope_attachment,
    make_seated_row_machine,
    make_straight_bar,
    orient_prop_to_handle,
    update_chest_press_arms,
    update_lever_press_arms,
    update_pec_deck_arms,
    update_rope_attachment,
)
from qa_check import run_exercise_qa  # noqa: E402
from rig_core import (  # noqa: E402
    BodyPoser,
    ease_cycle,
    lerp,
    load_clean_character,
    render_exercise_outputs,
    setup_camera_and_lights,
)


TOTAL_FRAMES = 32  # 32 frames @ 20 fps = 1.60 s smooth flicker-free seamless rep loop


def _move_stack(mover, t, travel=0.22, frame=None):
    if mover is None:
        return
    if "_base_z" not in mover:
        mover["_base_z"] = float(mover.location.z)
    mover.location.z = mover["_base_z"] + t * travel
    if frame is not None:
        mover.keyframe_insert("location", frame=frame)


# ============================================================================
# FAMILY 1: INCLINE DUMBBELL PRESS (1 exercise)
# ============================================================================

def build_ex_0314(scene, rig):
    """ex_0314: 哑铃上斜卧推 (Dumbbell Incline Bench Press, 45 deg)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    make_incline_bench(pf, seat_z=0.45, backrest_deg=44.0)
    db_l = make_dumbbell(pf, "Dumbbell.L")
    db_r = make_dumbbell(pf, "Dumbbell.R")

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = bottom (chest), 1 = top (pressed up)
        poser.reset_pose()
        poser.set_pelvis((0.0, -0.05, 0.56), pitch_deg=-44.0)
        poser.set_spine(flex_x_deg=4.0, head_pitch_deg=18.0)

        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.24, -0.58, 0.072), (sx * 0.14, -1.0, 0.15), foot_forward_world=(sx * 0.14, -1.0, 0.0))

            # Hand path: outside upper chest -> pressed overhead-chest converging slightly
            p_bot = Vector((sx * 0.33, -0.02, 1.02))
            p_top = Vector((sx * 0.17, -0.02, 1.44))
            h_pos = p_bot.lerp(p_top, t)
            # Dumbbell axis angled slightly inward (natural 15 deg press angle)
            h_axis = Vector((sx * 0.96, -0.26, 0.0)).normalized()
            pole = Vector((sx * 0.55, -0.15, -0.82))
            poser.set_clavicle(side, lift_deg=lerp(2.0, 10.0, t), forward_deg=lerp(-4.0, 6.0, t))
            poser.pose_arm_grip(
                side, h_pos, h_axis, pole,
                palm_face_world=Vector((0.0, -0.95, 0.30)),
                bar_radius=0.016, wrist_extension_deg=2.0,
            )
            orient_prop_to_handle(db_l if side == "L" else db_r, h_pos, h_axis, up_hint=Vector((0, 0, 1)), frame=fr)
        poser.keyframe_all(fr)

    setup_camera_and_lights(scene, (2.35, -2.55, 1.95), (0.0, 0.05, 0.88), lens=56.0, key_offset=(1.5, -1.7, 2.3), key_energy=125.0)


# ============================================================================
# FAMILY 2: STANDING & SEATED CABLE EXERCISES (8 exercises)
# ============================================================================

def build_ex_0233(scene, rig):
    """ex_0233: 绳索站立后三角肌划船（绳把） (Cable Standing Rear Delt Row w/ Rope)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, pulley_w = make_cable_tower(pf, loc=(0.0, -1.35, 0.0), pulley_z=1.46, height=2.05)
    rope = make_rope_attachment(pf, "Rope")
    cable = pf.tube_unit("MainCable", radius=0.0038, mat="cable")

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = arms extended forward, 1 = pulled back & wide to face/ears
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.06, 0.902), pitch_deg=lerp(2.0, -4.0, t))
        poser.set_spine(flex_x_deg=lerp(2.0, -4.0, t), head_pitch_deg=0.0)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.155, -0.02, 0.072), (sx * 0.06, -1.0, 0.0), foot_forward_world=(sx * 0.08, -1.0, 0.0))

        hl = Vector((0.08, -0.58, 1.40)).lerp(Vector((0.33, -0.14, 1.44)), t)
        hr = Vector((-0.08, -0.58, 1.40)).lerp(Vector((-0.33, -0.14, 1.44)), t)
        apex = Vector((0.0, lerp(-0.78, -0.34, t), 1.44))

        for side, sx, hpos in (("L", 1.0, hl), ("R", -1.0, hr)):
            # Rope leg runs from apex -> hpos; thumb side toward apex, pinky outward along rope leg
            rope_dir = (hpos - apex).normalized()
            pole = Vector((sx * 0.90, 0.28, 0.32))  # High flared elbows for rear delts!
            poser.set_clavicle(side, lift_deg=4.0, forward_deg=lerp(8.0, -10.0, t))
            poser.pose_arm_grip(
                side, hpos, rope_dir, pole,
                palm_face_world=Vector((-sx * 0.85, -0.50, 0.0)),
                bar_radius=0.0155, wrist_extension_deg=0.0,
            )
        update_rope_attachment(pf, rope, apex, hl, hr, frame=fr)
        pf.place_tube(cable, pulley_w, apex, frame=fr)
        _move_stack(mover, t, travel=0.26, frame=fr)
        poser.keyframe_all(fr)

    # Rear-3/4 view matching reference so rear delts, traps, upper back shine!
    setup_camera_and_lights(scene, (2.25, 2.25, 1.75), (0.0, -0.38, 1.02), lens=54.0, key_offset=(1.6, 1.6, 2.3), key_energy=130.0)


def build_ex_0192(scene, rig):
    """ex_0192: 绳索单臂侧平举 (Cable One Arm Lateral Raise)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    # Low cable pulley positioned slightly forward (y=-0.14) so cable clears thighs cleanly in front!
    _, mover, _ = make_cable_tower(pf, loc=(-0.86, -0.14, 0.0), pulley_z=0.22, height=2.05)
    tower_root = bpy.data.objects["CableTower / root"]
    tower_root.rotation_euler = Euler((0.0, 0.0, radians(-90.0)), "XYZ")
    pulley_w = Vector((-0.50, -0.14, 0.22))
    d_handle = make_d_handle(pf, "DHandle")
    cable = pf.tube_unit("MainCable", radius=0.0038, mat="cable")

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = left arm hanging naturally across front of hip, 1 = raised laterally to shoulder height
        poser.reset_pose()
        poser.set_pelvis((0.08, 0.0, 0.905), pitch_deg=0.0)
        poser.set_spine(flex_x_deg=0.0, side_y_deg=lerp(0.0, -2.5, t))
        # Tall natural shoulder-width stance (matching reference — NOT wide bowlegged stance!)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(
                side,
                (0.08 + sx * 0.155, -0.015, 0.072),
                (sx * 0.05, -1.0, 0.0),
                foot_forward_world=(sx * 0.08, -1.0, 0.0),
            )

        # Clean almost-straight sweeping arc for Left arm around left shoulder (0.264, -0.018, 1.371)
        sh_l = Vector((0.264, -0.018, 1.371))
        ang = lerp(radians(-96.0), radians(-2.0), t)
        rad = lerp(0.545, 0.530, t)
        hl = sh_l + Vector((rad * cos(ang), lerp(-0.16, -0.08, t), rad * sin(ang)))
        # Handle axis runs forward/back (+Y = index forward -> pinky back); palm faces down/inward naturally
        h_axis = Vector((0.0, 1.0, 0.0))
        # Blend elbow pole from OUTWARD-LEFT at Start (keeps entire left arm clearly outside waist!) to BACK at Peak!
        pole_l = Vector((0.90, 0.40, -0.15)).lerp(Vector((0.15, 0.96, -0.22)), t).normalized()
        poser.set_clavicle("L", lift_deg=lerp(0.0, 10.0, t))
        poser.pose_arm_grip(
            "L", hl, h_axis, pole_l,
            palm_face_world=Vector((-0.55 * (1.0 - t), 0.0, -0.84 - 0.16 * t)).normalized(),
            bar_radius=0.0155, wrist_extension_deg=0.0,
        )
        # Off-hand (Right) rests casually on right hip/waist (matching reference!)
        poser.pose_arm_relaxed(
            "R",
            Vector((-0.09, -0.04, 0.95)),
            Vector((-0.92, 0.35, -0.15)),
            palm_face_world=Vector((0.92, 0.35, -0.15)),
        )

        # Orient D-handle with ring pointing back toward low pulley
        pull_dir = (pulley_w - hl).normalized()
        orient_prop_to_handle(d_handle, hl, h_axis, up_hint=pull_dir, frame=fr)
        ring_w = hl + pull_dir * 0.115
        pf.place_tube(cable, pulley_w, ring_w, frame=fr)
        _move_stack(mover, t, travel=0.28, frame=fr)
        poser.keyframe_all(fr)

    # Clean front view centered nicely on athlete with tower on left edge
    setup_camera_and_lights(scene, (0.08, -3.28, 1.15), (0.0, 0.0, 0.95), lens=58.0, key_offset=(1.6, -2.0, 2.2), key_energy=135.0)


def build_ex_0200(scene, rig):
    """ex_0200: 绳索下压（绳附件） (Cable Rope Triceps Pushdown)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, pulley_w = make_cable_tower(pf, loc=(0.0, -1.16, 0.0), pulley_z=1.94, height=2.10)
    rope = make_rope_attachment(pf, "Rope")
    cable = pf.tube_unit("MainCable", radius=0.0038, mat="cable")

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = hands up near mid-chest (elbows outside ribs!), 1 = pushed down beside thighs
        poser.reset_pose()
        # Tall athletic stance matching reference (minimal 4 deg forward lean, straight legs)
        poser.set_pelvis((0.0, 0.04, 0.902), pitch_deg=4.0)
        poser.set_spine(flex_x_deg=2.0, head_pitch_deg=-4.0)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.145, 0.0, 0.072), (sx * 0.05, -1.0, 0.0), foot_forward_world=(sx * 0.07, -1.0, 0.0))

        hl = Vector((0.145, -0.34, 1.20)).lerp(Vector((0.23, -0.22, 0.85)), t)
        hr = Vector((-0.145, -0.34, 1.20)).lerp(Vector((-0.23, -0.22, 0.85)), t)
        apex = Vector((0.0, lerp(-0.44, -0.34, t), lerp(1.38, 1.02, t)))

        for side, sx, hpos in (("L", 1.0, hl), ("R", -1.0, hr)):
            rope_dir = (hpos - apex).normalized()
            # Strong outward+back+down pole keeps elbows cleanly OUTSIDE ribcage (X ≈ ±0.21) throughout!
            pole = Vector((sx * 0.72, 0.55, -0.42))
            poser.pose_arm_grip(
                side, hpos, rope_dir, pole,
                palm_face_world=Vector((-sx * 0.90, 0.0, -0.42)),
                bar_radius=0.0155, wrist_extension_deg=0.0,
            )
        update_rope_attachment(pf, rope, apex, hl, hr, frame=fr)
        pf.place_tube(cable, pulley_w, apex, frame=fr)
        _move_stack(mover, t, travel=0.25, frame=fr)
        poser.keyframe_all(fr)

    setup_camera_and_lights(scene, (2.60, -1.55, 1.42), (0.0, -0.42, 1.02), lens=54.0, key_offset=(1.8, -1.4, 2.3), key_energy=135.0)


def build_ex_0194(scene, rig):
    """ex_0194: 绳索过顶肱三头肌伸展（绳附件） (Cable Overhead Triceps Extension w/ Rope)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    # Tower behind athlete at +Y with low/mid pulley matching reference
    _, mover, _ = make_cable_tower(pf, loc=(0.0, 1.08, 0.0), pulley_z=0.42, height=2.05)
    bpy.data.objects["CableTower / root"].rotation_euler = Euler((0.0, 0.0, radians(180.0)), "XYZ")
    pulley_w = Vector((0.0, 0.70, 0.42))
    rope = make_rope_attachment(pf, "Rope")
    cable = pf.tube_unit("MainCable", radius=0.0038, mat="cable")

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = hands behind head, 1 = extended tall straight overhead
        poser.reset_pose()
        # Tall upright stance matching reference!
        poser.set_pelvis((0.0, 0.0, 0.902), pitch_deg=4.0)
        poser.set_spine(flex_x_deg=2.0, head_pitch_deg=-4.0)
        poser.pose_leg("L", (0.145, -0.08, 0.072), (0.05, -1.0, 0.0), foot_forward_world=(0.06, -1.0, 0.0))
        poser.pose_leg("R", (-0.145, 0.06, 0.072), (-0.05, -1.0, 0.0), foot_forward_world=(-0.06, -1.0, 0.0))

        hl = Vector((0.14, 0.08, 1.54)).lerp(Vector((0.11, -0.06, 1.88)), t)
        hr = Vector((-0.14, 0.08, 1.54)).lerp(Vector((-0.11, -0.06, 1.88)), t)
        apex = Vector((0.0, lerp(0.24, 0.12, t), lerp(1.36, 1.70, t)))

        for side, sx, hpos in (("L", 1.0, hl), ("R", -1.0, hr)):
            rope_dir = (hpos - apex).normalized()
            # Elbows pointing cleanly straight up-forward beside ears
            pole = Vector((sx * 0.28, -0.78, 0.55))
            poser.set_clavicle(side, lift_deg=16.0, forward_deg=4.0)
            poser.pose_arm_grip(
                side, hpos, rope_dir, pole,
                palm_face_world=Vector((-sx * 0.88, 0.0, 0.45)),
                bar_radius=0.0155, wrist_extension_deg=0.0,
            )
        update_rope_attachment(pf, rope, apex, hl, hr, frame=fr)
        pf.place_tube(cable, pulley_w, apex, frame=fr)
        _move_stack(mover, t, travel=0.26, frame=fr)
        poser.keyframe_all(fr)

    setup_camera_and_lights(scene, (2.25, -2.15, 1.48), (0.0, 0.22, 1.08), lens=52.0, key_offset=(1.6, -1.6, 2.4), key_energy=135.0)


def build_ex_0199(scene, rig):
    """ex_0199: 绳索下压（直臂）v.2 (Straight-Arm Cable Pulldown)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, pulley_w = make_cable_tower(pf, loc=(0.0, -1.32, 0.0), pulley_z=1.94, height=2.12)
    bar = make_straight_bar(pf, "StraightBar", width=0.60)
    cable = pf.tube_unit("MainCable", radius=0.0038, mat="cable")

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = straight arms out in front at eye level, 1 = swept cleanly down to thighs
        poser.reset_pose()
        # Tall erect athletic stance matching reference (NOT bent-over squat!)
        poser.set_pelvis((0.0, 0.06, 0.902), pitch_deg=6.0)
        poser.set_spine(flex_x_deg=2.0, head_pitch_deg=-4.0)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.145, 0.0, 0.072), (sx * 0.05, -1.0, 0.0), foot_forward_world=(sx * 0.07, -1.0, 0.0))

        # True straight-arm circular sweep around shoulder pivot (~(±0.18, -0.07, 1.35), radius 0.51m)
        ang = lerp(radians(22.0), radians(-70.0), t)
        bar_y = -0.07 - 0.51 * cos(ang)
        bar_z = 1.35 + 0.51 * sin(ang)
        bar_c = Vector((0.0, bar_y, bar_z))
        orient_prop_to_handle(bar, bar_c, Vector((1.0, 0.0, 0.0)), up_hint=(pulley_w - bar_c).normalized(), frame=fr)

        for side, sx in (("L", 1.0), ("R", -1.0)):
            hpos = bar_c + Vector((sx * 0.21, 0.0, 0.0))
            pole = Vector((sx * 0.35, 0.25, -0.90))  # Straight arms with natural soft 10 deg elbow
            poser.set_clavicle(side, lift_deg=lerp(8.0, -2.0, t))
            poser.pose_arm_grip(
                side, hpos, Vector((sx, 0.0, 0.0)), pole,
                palm_face_world=Vector((0.0, -sin(ang), -cos(ang))),
                bar_radius=0.0155, wrist_extension_deg=0.0,
            )
        pf.place_tube(cable, pulley_w, bar_c + Vector((0, 0, 0.022)), frame=fr)
        _move_stack(mover, t, travel=0.30, frame=fr)
        poser.keyframe_all(fr)

    # Rear-side 3/4 view showing lats/upper-back + full straight-arm arc clearly!
    setup_camera_and_lights(scene, (2.65, 1.20, 1.48), (0.0, -0.45, 1.04), lens=54.0, key_offset=(1.6, 1.4, 2.3), key_energy=135.0)


def build_ex_0197(scene, rig):
    """ex_0197: 绳索下拉（专业背阔肌杠） (Cable Lat Pulldown w/ Pro Lat Bar)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, pulley_w = make_lat_pulldown_machine(pf, tower_y=-0.95)
    lat_bar = make_pro_lat_bar(pf, "ProLatBar", width=0.96)
    cable = pf.tube_unit("MainCable", radius=0.0038, mat="cable")

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = overhead extended, 1 = pulled down to upper chest
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.08, 0.56), pitch_deg=lerp(-4.0, -13.0, t))
        poser.set_spine(flex_x_deg=lerp(2.0, -6.0, t), head_pitch_deg=6.0)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.16, -0.34, 0.072), (sx * 0.05, -1.0, 0.15), foot_forward_world=(sx * 0.08, -1.0, 0.0))

        bar_c = Vector((0.0, lerp(-0.08, -0.14, t), lerp(1.57, 1.14, t)))
        orient_prop_to_handle(lat_bar, bar_c, Vector((1.0, 0.0, 0.0)), up_hint=Vector((0, 0, 1)), frame=fr)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            hpos = bar_c + Vector((sx * 0.37, 0.0, -0.042))
            drop_ax = Vector((sx * 0.94, 0.0, -0.34)).normalized()
            pole = Vector((sx * 0.78, 0.25, -0.58))
            poser.set_clavicle(side, lift_deg=lerp(18.0, -2.0, t))
            poser.pose_arm_grip(
                side, hpos, drop_ax, pole,
                palm_face_world=Vector((0.0, -0.95, 0.30)),
                bar_radius=0.016, wrist_extension_deg=2.0,
            )
        pf.place_tube(cable, pulley_w, bar_c + Vector((0, 0, 0.024)), frame=fr)
        _move_stack(mover, t, travel=0.32, frame=fr)
        poser.keyframe_all(fr)

    # Rear-3/4 view matching reference so lats/upper-back glow brightly!
    setup_camera_and_lights(scene, (1.45, 2.75, 1.55), (0.0, -0.25, 1.04), lens=52.0, key_offset=(1.6, 2.0, 2.3), key_energy=135.0)


def build_ex_0218(scene, rig):
    """ex_0218: 绳索坐姿宽握划船 (Cable Seated Wide-Grip Row)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, pulley_w = make_seated_row_machine(pf, tower_y=-1.45)
    row_bar = make_straight_bar(pf, "WideRowBar", width=0.82)
    cable = pf.tube_unit("MainCable", radius=0.0038, mat="cable")

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = reaching forward, 1 = pulled back to torso
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.16, 0.54), pitch_deg=lerp(12.0, -6.0, t))
        poser.set_spine(flex_x_deg=lerp(6.0, -5.0, t), head_pitch_deg=lerp(-8.0, 4.0, t))
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(
                side, (sx * 0.14, -0.78, 0.30), (sx * 0.05, -0.35, 0.93),
                foot_forward_world=(0.0, -0.50, 0.86), foot_up_world=(0.0, 0.86, 0.50),
            )

        bar_c = Vector((0.0, lerp(-0.56, -0.10, t), lerp(0.84, 0.94, t)))
        orient_prop_to_handle(row_bar, bar_c, Vector((1.0, 0.0, 0.0)), up_hint=Vector((0, 0, 1)), frame=fr)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            hpos = bar_c + Vector((sx * 0.33, 0.0, 0.0))
            pole = Vector((sx * 0.92, 0.35, -0.10))
            poser.set_clavicle(side, lift_deg=2.0, forward_deg=lerp(10.0, -10.0, t))
            poser.pose_arm_grip(
                side, hpos, Vector((sx, 0.0, 0.0)), pole,
                palm_face_world=Vector((0.0, 0.0, -1.0)),
                bar_radius=0.016, wrist_extension_deg=0.0,
            )
        pf.place_tube(cable, pulley_w, bar_c + Vector((0, -0.02, 0.0)), frame=fr)
        _move_stack(mover, t, travel=0.28, frame=fr)
        poser.keyframe_all(fr)

    # Rear-3/4 view matching reference showing upper-back/lats & wide row pull!
    setup_camera_and_lights(scene, (2.35, 2.05, 1.55), (0.0, -0.45, 0.85), lens=50.0, key_offset=(1.8, 1.8, 2.3), key_energy=135.0)


def build_ex_0007(scene, rig):
    """ex_0007: 交替侧下拉 (Alternate Lateral Pulldown)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, pulley_w = make_lat_pulldown_machine(pf, tower_y=-0.95)
    pulley_l = pulley_w + Vector((0.26, 0.0, 0.0))
    pulley_r = pulley_w + Vector((-0.26, 0.0, 0.0))
    pf.box("LatStation / twin_bar", (0.62, 0.06, 0.055), (0.0, pulley_w.y, pulley_w.z + 0.06), mat="frame")
    dh_l = make_d_handle(pf, "DHandle.L")
    dh_r = make_d_handle(pf, "DHandle.R")
    cab_l = pf.tube_unit("Cable.L", radius=0.0038, mat="cable")
    cab_r = pf.tube_unit("Cable.R", radius=0.0038, mat="cable")

    for fr in range(1, TOTAL_FRAMES + 1):
        ph = (fr - 1) / float(TOTAL_FRAMES)
        t_l = 0.5 * (1.0 - cos(2.0 * pi * ph))
        t_r = 0.5 * (1.0 - cos(2.0 * pi * ((ph + 0.5) % 1.0)))
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.08, 0.56), pitch_deg=-8.0)
        poser.set_spine(flex_x_deg=-2.0, side_y_deg=lerp(-4.0, 4.0, t_l))
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.16, -0.34, 0.072), (sx * 0.05, -1.0, 0.15), foot_forward_world=(sx * 0.08, -1.0, 0.0))

        for side, sx, t_arm, dh, cab, pul in (
            ("L", 1.0, t_l, dh_l, cab_l, pulley_l),
            ("R", -1.0, t_r, dh_r, cab_r, pulley_r),
        ):
            hpos = Vector((sx * lerp(0.26, 0.30, t_arm), lerp(-0.06, -0.10, t_arm), lerp(1.57, 1.08, t_arm)))
            pole = Vector((sx * 0.72, 0.30, -0.62))
            poser.set_clavicle(side, lift_deg=lerp(18.0, -2.0, t_arm))
            poser.pose_arm_grip(
                side, hpos, Vector((sx, 0.0, 0.0)), pole,
                palm_face_world=Vector((0.0, -0.95, 0.25)),
                bar_radius=0.0155, wrist_extension_deg=2.0,
            )
            pull_dir = (pul - hpos).normalized()
            orient_prop_to_handle(dh, hpos, Vector((sx, 0.0, 0.0)), up_hint=pull_dir, frame=fr)
            pf.place_tube(cab, pul, hpos + pull_dir * 0.115, frame=fr)

        _move_stack(mover, max(t_l, t_r), travel=0.22, frame=fr)
        poser.keyframe_all(fr)

    setup_camera_and_lights(scene, (1.85, 2.55, 1.55), (0.0, -0.22, 1.04), lens=52.0, key_offset=(1.6, 2.0, 2.3), key_energy=135.0)


# ============================================================================
# FAMILY 3: SEATED UPPER-BODY MACHINES (5 exercises)
# ============================================================================

def build_ex_2318(scene, rig):
    """ex_2318: 固定器械肩推 v.3 (Plate-Loaded Lever Shoulder Press — NO weight stack tower!)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, pivots = make_plate_loaded_shoulder_press(pf, "ShoulderPress", seat_z=0.45)

    # P3: Deltoids PRIMARY (1.0), Triceps SECONDARY (0.5)
    from render_bench import apply_weights
    apply_weights(bpy.data.materials["Matte gray skin / catalog muscle weights"], {"deltoids": 1.0, "triceps": 0.5}, side="both")

    hand_targets = {}
    foot_targets = {}
    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = independent handles IN FRONT of shoulders, 1 = pressed overhead!
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.0, 0.54), pitch_deg=-10.0)
        poser.set_spine(flex_x_deg=-2.0, head_pitch_deg=6.0)

        foot_targets[fr] = {}
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.20, -0.44, 0.071), (sx * 0.06, -1.0, 0.12), foot_forward_world=(sx * 0.08, -1.0, 0.0))
            foot_targets[fr][side] = 0.0

        # Pivot angle around local +X: -12 deg lifts boom slightly UP (+Z) at Start (y≈-0.14 IN FRONT of shoulders!),
        # -54 deg lifts boom smoothly UP & CONVERGING overhead to Peak (z≈1.51)!
        # Note: rotating local (0, -L, 0) around +X by (-ang) lifts -Y UP to (+L sin(ang)) in Z!
        ang = lerp(radians(10.0), radians(56.0), t)
        hand_targets[fr] = {}
        for side, sx in (("L", 1.0), ("R", -1.0)):
            piv, h_local = pivots[side]
            piv.rotation_mode = "XYZ"
            piv.rotation_euler = Euler((-ang, 0.0, 0.0), "XYZ")
            piv.keyframe_insert("rotation_euler", frame=fr)
            bpy.context.view_layer.update()
            hpos = piv.matrix_world @ h_local
            hand_targets[fr][side] = hpos.copy()
            # Handle axis along carrier's local X (slightly toed-in!)
            h_axis = (piv.matrix_world.to_3x3() @ Vector((sx, 0.0, 0.0))).normalized()
            pole = Vector((sx * 0.65, -0.22, -0.72))
            poser.set_clavicle(side, lift_deg=lerp(2.0, 16.0, t))
            poser.pose_arm_grip(
                side, hpos, h_axis, pole,
                palm_face_world=Vector((0.0, -0.98, 0.18)),
                bar_radius=0.016, wrist_extension_deg=2.0,
            )
        poser.keyframe_all(fr)

    # P1 Camera (2318): Front-3/4 view — overhead vertical press plane clearly visible, deltoids & triceps visible,
    # head unobstructed (handles start strictly IN FRONT of shoulders), full plate-loaded A-frame + plates in frame.
    setup_camera_and_lights(
        scene,
        (2.15, -2.35, 1.48), (0.0, 0.18, 0.94), lens=47.0,
        key_offset=(1.6, -1.6, 2.3), key_energy=135.0,
        check_cam_loc=(2.75, -0.15, 1.25), check_cam_target=(0.0, 0.12, 0.96), check_lens=46.0,
    )

    def _sync(sc, r):
        import math
        piv_l = pivots["L"][0]
        prop_deg = math.degrees(-piv_l.rotation_euler.x)
        sh = r.matrix_world @ r.pose.bones["upperarm01.L"].head
        wr = r.matrix_world @ r.pose.bones["wrist.L"].head
        d = wr - sh
        j_deg = math.degrees(math.atan2(d.z, max(0.05, d.x)))
        return prop_deg, j_deg

    return {"hand_targets": hand_targets, "foot_targets": foot_targets, "sync_spec": _sync}


def build_ex_0602(scene, rig):
    """ex_0602: 固定器械坐姿反向飞鸟 (Lever Seated Reverse Fly)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, pivots = make_pec_deck_frame(pf, "ReverseFly", stack_loc=(0.0, -0.96, 0.0), seat_z=0.46, facing_pad=True)

    # P3: Rear deltoids PRIMARY (1.0), upper-back SECONDARY (0.5)
    from render_bench import apply_weights
    apply_weights(bpy.data.materials["Matte gray skin / catalog muscle weights"], {"deltoids": 1.0, "upper-back": 0.5}, side="both")

    hand_targets = {}
    foot_targets = {}
    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = hands close together in front of chest pad, 1 = wide rear-delt T-sweep!
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.04, 0.55), pitch_deg=6.0)
        poser.set_spine(flex_x_deg=2.0, head_pitch_deg=-4.0)

        foot_targets[fr] = {}
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.22, -0.34, 0.071), (sx * 0.10, -1.0, 0.12), foot_forward_world=(sx * 0.12, -1.0, 0.0))
            foot_targets[fr][side] = 0.0

        # Full circular arc around overhead shoulder-aligned vertical pivots:
        # Start ang=98 deg -> hands brought CLOSE together in front of chest pad (x≈±0.14, y≈-0.47)!
        # Peak ang=-4 deg  -> arms swept wide & slightly back (x≈±0.65, y≈+0.01)!
        ang = lerp(radians(96.0), radians(-4.0), t)
        hand_targets[fr] = {}
        for side, sx in (("L", 1.0), ("R", -1.0)):
            piv, h_local = pivots[side]
            piv.rotation_mode = "XYZ"
            piv.rotation_euler = Euler((0.0, 0.0, -sx * ang), "XYZ")
            piv.keyframe_insert("rotation_euler", frame=fr)
            bpy.context.view_layer.update()
            hpos = piv.matrix_world @ h_local
            hand_targets[fr][side] = hpos.copy()

            pole = Vector((sx * 0.88, 0.25, -0.25))
            poser.set_clavicle(side, lift_deg=2.0, forward_deg=lerp(12.0, -10.0, t))
            poser.pose_arm_grip(
                side, hpos, Vector((0.0, 0.0, -1.0)), pole,
                palm_face_world=Vector((-sx * sin(ang), -cos(ang), 0.0)),
                bar_radius=0.016, wrist_extension_deg=0.0,
            )
        _move_stack(mover, t, travel=0.26, frame=fr)
        poser.keyframe_all(fr)

    # P1 Camera (0602): Rear-3/4 elevated view — horizontal rear-delt sweep clearly visible, rear delts & upper-back
    # face camera directly, head unobstructed, full overhead cam bridge & front weight stack cleanly in frame.
    setup_camera_and_lights(
        scene,
        (2.25, 2.35, 1.65), (0.0, -0.28, 0.94), lens=46.0,
        key_offset=(1.6, 1.6, 2.3), key_energy=135.0,
        check_cam_loc=(0.0, 2.85, 2.35), check_cam_target=(0.0, -0.20, 0.98), check_lens=46.0,
    )

    def _sync(sc, r):
        import math
        piv_l = pivots["L"][0]
        prop_deg = math.degrees(-piv_l.rotation_euler.z)
        sh = r.matrix_world @ r.pose.bones["upperarm01.L"].head
        wr = r.matrix_world @ r.pose.bones["wrist.L"].head
        d = wr - sh
        j_deg = math.degrees(math.atan2(-d.y, d.x))
        return prop_deg, j_deg

    return {"hand_targets": hand_targets, "foot_targets": foot_targets, "sync_spec": _sync}


def build_ex_0596(scene, rig):
    """ex_0596: 固定器械坐姿飞鸟 (Lever Seated Pec Fly)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, pivots = make_pec_deck_frame(pf, "SeatedFly", stack_loc=(0.0, 0.86, 0.0), seat_z=0.46, facing_pad=False)

    # P3: Chest PRIMARY (1.0), Anterior deltoids SECONDARY (0.5)
    from render_bench import apply_weights
    apply_weights(bpy.data.materials["Matte gray skin / catalog muscle weights"], {"chest": 1.0, "deltoids": 0.5}, side="both")

    hand_targets = {}
    foot_targets = {}
    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = wide open chest stretch, 1 = hands squeezed together in front of chest!
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.02, 0.55), pitch_deg=-8.0)
        poser.set_spine(flex_x_deg=-2.0, head_pitch_deg=4.0)

        foot_targets[fr] = {}
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.18, -0.44, 0.071), (sx * 0.06, -1.0, 0.12), foot_forward_world=(sx * 0.08, -1.0, 0.0))
            foot_targets[fr][side] = 0.0

        # True circular arc around overhead shoulder-aligned pivots: 6 deg (wide open) -> 96 deg (handles close together in front!)
        ang = lerp(radians(6.0), radians(96.0), t)
        hand_targets[fr] = {}
        for side, sx in (("L", 1.0), ("R", -1.0)):
            piv, h_local = pivots[side]
            piv.rotation_mode = "XYZ"
            piv.rotation_euler = Euler((0.0, 0.0, -sx * ang), "XYZ")
            piv.keyframe_insert("rotation_euler", frame=fr)
            bpy.context.view_layer.update()
            hpos = piv.matrix_world @ h_local
            hand_targets[fr][side] = hpos.copy()

            pole = Vector((sx * 0.72, 0.58, -0.25))
            poser.set_clavicle(side, lift_deg=0.0, forward_deg=lerp(-8.0, 12.0, t))
            poser.pose_arm_grip(
                side, hpos, Vector((0.0, 0.0, -1.0)), pole,
                palm_face_world=Vector((-sx * sin(ang), -cos(ang), 0.0)),
                bar_radius=0.016, wrist_extension_deg=0.0,
            )
        _move_stack(mover, t, travel=0.26, frame=fr)
        poser.keyframe_all(fr)

    # P1 Camera (0596): Front-3/4 elevated view — horizontal pec-fly circular arc clearly visible, pectorals face camera,
    # head unobstructed, full overhead cam bridge & rear weight stack cleanly framed.
    setup_camera_and_lights(
        scene,
        (2.15, -2.55, 1.58), (0.0, 0.18, 0.94), lens=46.0,
        key_offset=(1.6, -1.8, 2.3), key_energy=135.0,
        check_cam_loc=(0.0, -2.85, 2.35), check_cam_target=(0.0, 0.05, 0.96), check_lens=46.0,
    )

    def _sync(sc, r):
        import math
        piv_l = pivots["L"][0]
        prop_deg = math.degrees(-piv_l.rotation_euler.z)
        sh = r.matrix_world @ r.pose.bones["upperarm01.L"].head
        wr = r.matrix_world @ r.pose.bones["wrist.L"].head
        d = wr - sh
        j_deg = math.degrees(math.atan2(-d.y, d.x))
        return prop_deg, j_deg

    return {"hand_targets": hand_targets, "foot_targets": foot_targets, "sync_spec": _sync}


def build_ex_1301(scene, rig):
    """ex_1301: 器械内侧胸推 (Converging Seated Chest Press — independent side-pivoting arms, ZERO cross-bar!)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, pivots = make_chest_press_frame(pf, "ChestPress", stack_loc=(0.0, 0.96, 0.0), seat_z=0.45)

    # P3: Chest PRIMARY (1.0), Triceps SECONDARY (0.5)
    from render_bench import apply_weights
    apply_weights(bpy.data.materials["Matte gray skin / catalog muscle weights"], {"chest": 1.0, "triceps": 0.5}, side="both")

    hand_targets = {}
    foot_targets = {}
    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = handles beside outer chest (elbows back!), 1 = pressed forward & converging!
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.0, 0.54), pitch_deg=-10.0)
        poser.set_spine(flex_x_deg=-2.0, head_pitch_deg=5.0)

        foot_targets[fr] = {}
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.18, -0.44, 0.071), (sx * 0.06, -1.0, 0.12), foot_forward_world=(sx * 0.08, -1.0, 0.0))
            foot_targets[fr][side] = 0.0

        # Rotate rigid inward-angled side levers around local +X:
        # Start (-14 deg): lever tilts back -> handle at (±0.33, -0.09, 0.96) beside mid/lower chest!
        # Peak  (+28 deg): lever tilts forward & inward -> handle at (±0.15, -0.50, 0.92) converging in front of chest!
        ang = lerp(radians(-14.0), radians(28.0), t)
        hand_targets[fr] = {}
        for side, sx in (("L", 1.0), ("R", -1.0)):
            piv, h_local = pivots[side]
            piv.rotation_mode = "XYZ"
            piv.rotation_euler = Euler((ang, 0.0, 0.0), "XYZ")
            piv.keyframe_insert("rotation_euler", frame=fr)
            bpy.context.view_layer.update()
            hpos = piv.matrix_world @ h_local
            hand_targets[fr][side] = hpos.copy()
            # Handle axis runs vertically down along lever's local -Z
            h_axis = (piv.matrix_world.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()
            pole = Vector((sx * 0.72, 0.62, -0.32))
            poser.set_clavicle(side, lift_deg=0.0, forward_deg=lerp(-10.0, 12.0, t))
            poser.pose_arm_grip(
                side, hpos, h_axis, pole,
                palm_face_world=Vector((-sx * 0.68, -0.73, 0.0)).normalized(),
                bar_radius=0.016, wrist_extension_deg=2.0,
            )
        _move_stack(mover, t, travel=0.26, frame=fr)
        poser.keyframe_all(fr)

    # P1 Camera (1301): Front-3/4 elevated view — forward converging press arc clearly visible, pectorals face camera,
    # head unobstructed, independent side-pivoting arms & rear weight stack cleanly framed.
    setup_camera_and_lights(
        scene,
        (2.25, -2.35, 1.52), (0.0, 0.16, 0.92), lens=47.0,
        key_offset=(1.6, -1.7, 2.3), key_energy=135.0,
        check_cam_loc=(0.0, -2.85, 2.25), check_cam_target=(0.0, 0.05, 0.92), check_lens=46.0,
    )

    def _sync(sc, r):
        import math
        piv_l = pivots["L"][0]
        prop_deg = math.degrees(piv_l.rotation_euler.x)
        wr = r.matrix_world @ r.pose.bones["wrist.L"].head
        return prop_deg, -wr.y * 100.0

    return {"hand_targets": hand_targets, "foot_targets": foot_targets, "sync_spec": _sync}


def build_ex_0592(scene, rig):
    """ex_0592: 固定器械牧师凳弯举 (Lever Preacher Curl — 3/4 side view so full forearm curl is 100% visible!)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, (piv, hl_local, hr_local) = make_preacher_curl_machine(pf, seat_z=0.48)

    # P3: Biceps PRIMARY (1.0), Forearm SECONDARY (0.5)
    from render_bench import apply_weights
    apply_weights(bpy.data.materials["Matte gray skin / catalog muscle weights"], {"biceps": 1.0, "forearm": 0.5}, side="both")

    hand_targets = {}
    foot_targets = {}
    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = forearms extended down pad, 1 = curled up toward shoulders!
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.15, 0.56), pitch_deg=16.0)
        poser.set_spine(flex_x_deg=6.0, head_pitch_deg=-12.0)

        foot_targets[fr] = {}
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.22, -0.30, 0.071), (sx * 0.12, -1.0, 0.12), foot_forward_world=(sx * 0.12, -1.0, 0.0))
            foot_targets[fr][side] = 0.0

        # Rotate rigid elbow-aligned curl cam around local +X:
        # At rot_x = 0: curl bar points horizontal forward (-Y).
        # Rotating by (-ang): +ang lifts local (0, -R, 0) UP toward +Z!
        # Start ang = -28 deg (extended down pad -> elbow ~140 deg), Peak ang = +74 deg (curled up -> elbow ~44 deg)!
        ang = lerp(radians(-28.0), radians(74.0), t)
        piv.rotation_mode = "XYZ"
        piv.rotation_euler = Euler((-ang, 0.0, 0.0), "XYZ")
        piv.keyframe_insert("rotation_euler", frame=fr)
        bpy.context.view_layer.update()

        hand_targets[fr] = {}
        for side, sx, h_loc in (("L", 1.0, hl_local), ("R", -1.0, hr_local)):
            hpos = piv.matrix_world @ h_loc
            hand_targets[fr][side] = hpos.copy()
            pole = Vector((sx * 0.10, -0.48, -0.87))
            poser.pose_arm_grip(
                side, hpos, Vector((sx, 0.0, 0.0)), pole,
                palm_face_world=Vector((0.0, sin(ang), cos(ang))),
                bar_radius=0.016, wrist_extension_deg=0.0,
            )
        _move_stack(mover, t, travel=0.22, frame=fr)
        poser.keyframe_all(fr)

    # P1 Camera (0592): 3/4 SIDE-elevated view — sagittal forearm curl plane nearly perpendicular to camera,
    # upper arm resting on top of sloped preacher pad + full forearm curl + bright red biceps + head + machine 100% visible!
    setup_camera_and_lights(
        scene,
        (2.35, -1.40, 1.48), (0.0, -0.24, 0.84), lens=47.0,
        key_offset=(1.8, -1.4, 2.3), key_energy=135.0,
        check_cam_loc=(2.70, -0.35, 1.32), check_cam_target=(0.0, -0.24, 0.84), check_lens=47.0,
    )

    def _sync(sc, r):
        import math
        prop_deg = math.degrees(-piv.rotation_euler.x)
        el = r.matrix_world @ r.pose.bones["lowerarm01.L"].head
        wr = r.matrix_world @ r.pose.bones["wrist.L"].head
        d = wr - el
        j_deg = math.degrees(math.atan2(d.z, -d.y))
        return prop_deg, j_deg

    return {"hand_targets": hand_targets, "foot_targets": foot_targets, "sync_spec": _sync}


# ============================================================================
# FAMILY 4: LOWER-BODY MACHINES (4 exercises)
# ============================================================================

def build_ex_0585(scene, rig):
    """ex_0585: 固定器械腿伸展 (Lever Leg Extension)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, piv = make_leg_extension_machine(pf, seat_z=0.56)

    # P3: Clean primary quadriceps highlight
    from render_bench import apply_weights
    apply_weights(bpy.data.materials["Matte gray skin / catalog muscle weights"], {"quadriceps": 1.0}, side="both")

    hand_targets = {}
    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = knees bent ~90 deg, 1 = knees extended ~8 deg (no hyperextension!)
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.08, 0.65), pitch_deg=-13.0)
        poser.set_spine(flex_x_deg=-2.0, head_pitch_deg=8.0)

        hand_targets[fr] = {}
        for side, sx in (("L", 1.0), ("R", -1.0)):
            h_tgt = Vector((sx * 0.25, -0.02, 0.53))
            hand_targets[fr][side] = h_tgt
            poser.pose_arm_grip(
                side, h_tgt, Vector((0.0, -1.0, 0.0)),
                Vector((sx * 0.55, 0.70, -0.35)),
                palm_face_world=Vector((-sx, 0.0, 0.0)),
                bar_radius=0.0155, wrist_extension_deg=0.0,
            )

        # Shin swings around true knee joint (y = -0.35, z = 0.61) from -88 deg (bent) to -10 deg (full clean extension!)
        ang = lerp(radians(-88.0), radians(-10.0), t)
        shin_len = poser.lower_leg_len
        ank_y = -0.35 - shin_len * cos(ang)
        ank_z = 0.61 + shin_len * sin(ang)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            shin_vec = Vector((0.0, -cos(ang), sin(ang))).normalized()
            foot_fwd = Vector((0.0, sin(ang), cos(ang))).normalized()
            poser.pose_leg(
                side, (sx * 0.14, ank_y, ank_z), (0.0, -1.0, 0.35),
                foot_forward_world=foot_fwd, foot_up_world=-shin_vec,
            )

        # Rotate rigid knee-aligned pivot arm synchronously with shin angle!
        piv.rotation_mode = "XYZ"
        piv.rotation_euler = Euler((-ang, 0.0, 0.0), "XYZ")
        piv.keyframe_insert("rotation_euler", frame=fr)
        _move_stack(mover, t, travel=0.24, frame=fr)
        poser.keyframe_all(fr)

    # P1 Camera (0585): Front-3/4 view — sagittal knee extension plane clearly visible, quadriceps face camera,
    # head unobstructed, full machine + top stack frame + knee-aligned swing arm cleanly inside frame.
    setup_camera_and_lights(
        scene,
        (2.45, -2.35, 1.48), (-0.12, -0.10, 0.76), lens=45.0,
        key_offset=(1.6, -1.6, 2.3), key_energy=135.0,
        check_cam_loc=(2.85, -0.35, 1.15), check_cam_target=(-0.05, -0.22, 0.72), check_lens=46.0,
    )

    def _sync(sc, r):
        import math
        prop_deg = math.degrees(-piv.rotation_euler.x)
        kn = r.matrix_world @ r.pose.bones["lowerleg01.L"].head
        ank = r.matrix_world @ r.pose.bones["foot.L"].head
        d = ank - kn
        j_deg = math.degrees(math.atan2(d.z, -d.y))
        return prop_deg, j_deg

    return {"hand_targets": hand_targets, "sync_spec": _sync}


def build_ex_0586(scene, rig):
    """ex_0586: 固定器械俯卧腿弯举 (Lever Lying Leg Curl)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, piv = make_prone_leg_curl_machine(pf)

    # P3: Hamstrings PRIMARY (1.0), Calves SECONDARY (0.5) — eliminates overly red calves!
    from render_bench import apply_weights
    apply_weights(bpy.data.materials["Matte gray skin / catalog muscle weights"], {"hamstring": 1.0, "calves": 0.5}, side="both")

    hand_targets = {}
    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = legs extended back (-12 deg), 1 = curled toward glutes (+96 deg)
        poser.reset_pose()
        # Angled hip-flexion prone posture: hips perched cleanly on elevated bench apex (y=0.14, z=0.71)!
        poser.set_pelvis((0.0, 0.14, 0.71), pitch_deg=76.0)
        poser.set_spine(flex_x_deg=-10.0, head_pitch_deg=-46.0)

        hand_targets[fr] = {}
        for side, sx in (("L", 1.0), ("R", -1.0)):
            h_tgt = Vector((sx * 0.22, -0.58, 0.36))
            hand_targets[fr][side] = h_tgt
            poser.pose_arm_grip(
                side, h_tgt, Vector((0.0, -0.37, -0.93)).normalized(),
                Vector((sx * 0.58, 0.25, -0.78)),
                palm_face_world=Vector((-sx, 0.0, 0.0)),
                bar_radius=0.0155, wrist_extension_deg=0.0,
            )

        # Legs curl around true knee-aligned pivot (y = 0.53, z = 0.53) from -12 deg to +96 deg
        ang = lerp(radians(-12.0), radians(96.0), t)
        shin_len = poser.lower_leg_len
        ank_y = 0.53 + shin_len * cos(ang)
        ank_z = 0.53 + shin_len * sin(ang)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            shin_vec = Vector((0.0, cos(ang), sin(ang))).normalized()
            foot_fwd = Vector((0.0, sin(ang), -cos(ang))).normalized()
            poser.pose_leg(
                side, (sx * 0.13, ank_y, ank_z), (0.0, 0.0, -1.0),
                foot_forward_world=foot_fwd, foot_up_world=-shin_vec,
            )

        # Rotate rigid knee-aligned pivot arm synchronously with shin angle!
        piv.rotation_mode = "XYZ"
        piv.rotation_euler = Euler((ang, 0.0, 0.0), "XYZ")
        piv.keyframe_insert("rotation_euler", frame=fr)
        _move_stack(mover, t, travel=0.22, frame=fr)
        poser.keyframe_all(fr)

    # P1 Camera (0586): Clean side / slight rear-side view — sagittal leg curl plane perpendicular to camera,
    # hamstrings & calves 100% unobstructed (weight stack sits behind torso on far -X side), head & full machine visible.
    setup_camera_and_lights(
        scene,
        (2.85, 0.45, 1.25), (-0.08, 0.06, 0.68), lens=45.0,
        key_offset=(1.8, 0.6, 2.3), key_energy=135.0,
        check_cam_loc=(2.15, 1.85, 1.48), check_cam_target=(-0.08, 0.10, 0.68), check_lens=45.0,
    )

    def _sync(sc, r):
        import math
        prop_deg = math.degrees(piv.rotation_euler.x)
        kn = r.matrix_world @ r.pose.bones["lowerleg01.L"].head
        ank = r.matrix_world @ r.pose.bones["foot.L"].head
        d = ank - kn
        j_deg = math.degrees(math.atan2(d.z, d.y))
        return prop_deg, j_deg

    return {"hand_targets": hand_targets, "sync_spec": _sync}


def _build_hip_exercise(scene, rig, abduction=False):
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    name = "HipAbduction" if abduction else "HipAdduction"
    _, mover, pivots = make_hip_machine(pf, name=name, seat_z=0.52, abduction=abduction)

    # P3: Clean primary highlight — adductors (inner thighs) for 0598, gluteal (hip abductors) for 0597
    from render_bench import apply_weights
    mat = bpy.data.materials["Matte gray skin / catalog muscle weights"]
    apply_weights(mat, {"gluteal": 1.0} if abduction else {"adductors": 1.0}, side="both")

    hand_targets = {}
    foot_targets = {}

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)
        # Adduction (0598): wide open -> squeezed closed; Abduction (0597): closed -> pushed wide open in horizontal plane!
        open_amt = t if abduction else (1.0 - t)
        spread = lerp(radians(12.0), radians(40.0), open_amt)

        poser.reset_pose()
        poser.set_pelvis((0.0, 0.08, 0.61), pitch_deg=-13.0)
        poser.set_spine(flex_x_deg=-2.0, head_pitch_deg=7.0)

        hand_targets[fr] = {}
        foot_targets[fr] = {}
        for side, sx in (("L", 1.0), ("R", -1.0)):
            h_tgt = Vector((sx * 0.26, 0.02, 0.50))
            hand_targets[fr][side] = h_tgt
            poser.pose_arm_grip(
                side, h_tgt, Vector((0.0, -1.0, 0.0)),
                Vector((sx * 0.55, 0.70, -0.35)),
                palm_face_world=Vector((-sx, 0.0, 0.0)),
                bar_radius=0.0155, wrist_extension_deg=0.0,
            )

            # Rotate rigid vertical-axis pivot arm by exact horizontal hip spread angle!
            piv, footrest_local_top = pivots[side]
            piv.rotation_mode = "XYZ"
            piv.rotation_euler = Euler((0.0, 0.0, sx * spread), "XYZ")
            piv.keyframe_insert("rotation_euler", frame=fr)
            bpy.context.view_layer.update()

            # Compute exact world position of swinging footrest top -> plant foot SOLIDLY on footrest!
            foot_top_w = piv.matrix_world @ footrest_local_top
            ankle_w = foot_top_w + Vector((0.0, 0.0, 0.071))
            foot_targets[fr][side] = float(foot_top_w.z)
            # Horizontal thigh sweep: knee pole points along swung leg direction & slightly upward!
            knee_dir = Vector((sx * sin(spread), -cos(spread), 0.38)).normalized()
            poser.pose_leg(
                side, ankle_w, knee_dir,
                foot_forward_world=(sx * sin(spread), -cos(spread), 0.0),
                foot_up_world=(0.0, 0.0, 1.0),
            )

        _move_stack(mover, t, travel=0.24, frame=fr)
        poser.keyframe_all(fr)

    if abduction:
        # P1 Camera (0597): Front-3/4 elevated view — horizontal leg abduction plane clearly visible,
        # lateral hip/gluteal highlight faces camera, head unobstructed, entire machine + footrests in frame.
        setup_camera_and_lights(
            scene,
            (1.78, -2.22, 1.48), (-0.08, 0.12, 0.74), lens=49.0,
            key_offset=(1.6, -1.8, 2.3), key_energy=135.0,
            check_cam_loc=(0.0, -2.85, 1.55), check_cam_target=(0.0, 0.05, 0.74), check_lens=48.0,
        )
    else:
        # P1 Camera (0598): Near-front view — horizontal leg adduction plane perpendicular to camera,
        # inner-thigh adductor highlight faces camera cleanly, head & full machine unobstructed.
        setup_camera_and_lights(
            scene,
            (0.42, -2.75, 1.42), (-0.06, 0.12, 0.74), lens=50.0,
            key_offset=(1.4, -1.9, 2.3), key_energy=135.0,
            check_cam_loc=(2.10, -1.65, 1.55), check_cam_target=(-0.05, 0.08, 0.74), check_lens=48.0,
        )

    def _sync(sc, r):
        piv_l = pivots["L"][0]
        prop_deg = abs(piv_l.rotation_euler.z) * 180.0 / pi
        hip = r.matrix_world @ r.pose.bones["upperleg01.L"].head
        kn = r.matrix_world @ r.pose.bones["lowerleg01.L"].head
        d = (kn - hip)
        import math
        j_deg = abs(math.degrees(math.atan2(d.x, -d.y)))
        return prop_deg, j_deg

    return {"hand_targets": hand_targets, "foot_targets": foot_targets, "sync_spec": _sync}


def build_ex_0598(scene, rig):
    """ex_0598: 固定器械坐姿髋内收 (Lever Seated Hip Adduction)"""
    return _build_hip_exercise(scene, rig, abduction=False)


def build_ex_0597(scene, rig):
    """ex_0597: 固定器械坐姿髋外展 (Lever Seated Hip Abduction)"""
    return _build_hip_exercise(scene, rig, abduction=True)


# ============================================================================
# REGISTRY & CLI RUNNER
# ============================================================================

GROUPS = {
    "incline_cable": [
        "ex_0314",
        "ex_0233", "ex_0192", "ex_0200", "ex_0194", "ex_0199", "ex_0197", "ex_0218", "ex_0007",
    ],
    "upper_machine": [
        "ex_2318", "ex_0602", "ex_0596", "ex_1301", "ex_0592",
    ],
    "leg_machine": [
        "ex_0585", "ex_0586", "ex_0598", "ex_0597",
    ],
}

BUILDERS = {
    "ex_0314": build_ex_0314,
    "ex_0233": build_ex_0233,
    "ex_0192": build_ex_0192,
    "ex_0200": build_ex_0200,
    "ex_0194": build_ex_0194,
    "ex_0199": build_ex_0199,
    "ex_0197": build_ex_0197,
    "ex_0218": build_ex_0218,
    "ex_0007": build_ex_0007,
    "ex_2318": build_ex_2318,
    "ex_0602": build_ex_0602,
    "ex_0596": build_ex_0596,
    "ex_1301": build_ex_1301,
    "ex_0592": build_ex_0592,
    "ex_0585": build_ex_0585,
    "ex_0586": build_ex_0586,
    "ex_0598": build_ex_0598,
    "ex_0597": build_ex_0597,
}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", choices=list(GROUPS.keys()) + ["all"], default="all")
    parser.add_argument("--only", nargs="*", help="Specific exercise keys, e.g. ex_0314 ex_0200")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--stills-only", action="store_true")
    parser.add_argument("--save-blends", action="store_true")
    parser.add_argument("--still-px", type=int, default=512)
    args = parser.parse_args(argv)

    keys = args.only if args.only else (
        [k for grp in GROUPS.values() for k in grp] if args.group == "all" else GROUPS[args.group]
    )
    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    for key in keys:
        print(f"=== Building {key} ===", flush=True)
        scene, rig, _ = load_clean_character(key, total_frames=TOTAL_FRAMES)
        qa_meta = BUILDERS[key](scene, rig)
        if qa_meta:
            qa = run_exercise_qa(
                scene, rig,
                hand_targets=qa_meta.get("hand_targets"),
                foot_targets=qa_meta.get("foot_targets"),
                sync_spec=qa_meta.get("sync_spec"),
            )
            print("  " + qa["report"], flush=True)
        if args.save_blends:
            bdir = out_dir / "blends"
            bdir.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(bdir / f"{key}.blend"))
        gif = render_exercise_outputs(scene, key, out_dir, stills_only=args.stills_only, still_px=args.still_px)
        if gif:
            print(f"  -> {gif.name}: {gif.stat().st_size:,} bytes", flush=True)
        else:
            print(f"  -> 6 QA stills rendered for {key}", flush=True)


if __name__ == "__main__":
    main()
