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
    make_d_handle,
    make_dumbbell,
    make_hip_machine,
    make_incline_bench,
    make_lat_pulldown_machine,
    make_leg_extension_machine,
    make_lever_press_frame,
    make_pec_deck_frame,
    make_preacher_curl_machine,
    make_pro_lat_bar,
    make_prone_leg_curl_machine,
    make_rope_attachment,
    make_seated_row_machine,
    make_straight_bar,
    orient_prop_to_handle,
    update_lever_press_arms,
    update_pec_deck_arms,
    update_rope_attachment,
)
from rig_core import (  # noqa: E402
    BodyPoser,
    ease_cycle,
    lerp,
    load_clean_character,
    render_exercise_outputs,
    setup_camera_and_lights,
)


TOTAL_FRAMES = 24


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
            poser.pose_leg(side, (sx * 0.25, -0.58, 0.072), (sx * 0.26, -0.48, 0.54), foot_forward_world=(sx * 0.15, -1.0, 0.0))

            # Hand path: outside upper chest -> pressed overhead-chest converging slightly
            p_bot = Vector((sx * 0.31, -0.02, 1.04))
            p_top = Vector((sx * 0.18, -0.02, 1.44))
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
        poser.set_pelvis((0.0, 0.06, 0.89), pitch_deg=lerp(4.0, -3.0, t))
        poser.set_spine(flex_x_deg=lerp(4.0, -4.0, t), head_pitch_deg=0.0)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.21, -0.02, 0.072), (sx * 0.22, -0.30, 0.48))

        hl = Vector((0.09, -0.60, 1.40)).lerp(Vector((0.33, -0.14, 1.44)), t)
        hr = Vector((-0.09, -0.60, 1.40)).lerp(Vector((-0.33, -0.14, 1.44)), t)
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
    # Low cable pulley positioned on the athlete's RIGHT side (-X), athlete raises LEFT arm (+X)
    _, mover, _ = make_cable_tower(pf, loc=(-0.92, 0.0, 0.0), pulley_z=0.22, height=2.05)
    # Rotate cable tower to face +X toward athlete
    tower_root = bpy.data.objects["CableTower / root"]
    tower_root.rotation_euler = Euler((0.0, 0.0, radians(-90.0)), "XYZ")
    pulley_w = Vector((-0.56, 0.0, 0.22))
    d_handle = make_d_handle(pf, "DHandle")
    cable = pf.tube_unit("MainCable", radius=0.0038, mat="cable")

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = hand in front of right thigh, 1 = raised laterally to shoulder height
        poser.reset_pose()
        poser.set_pelvis((0.06, 0.0, 0.90), pitch_deg=2.0)
        poser.set_spine(flex_x_deg=2.0, side_y_deg=lerp(0.0, -3.0, t))
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (0.06 + sx * 0.22, -0.02, 0.072), (0.06 + sx * 0.22, -0.30, 0.48))

        # Sweeping arc for Left arm (radius ~0.50m from left shoulder (0.24, -0.02, 1.37))
        ang = lerp(radians(-102.0), radians(4.0), t)
        sh_l = Vector((0.24, -0.02, 1.37))
        hl = sh_l + Vector((0.49 * cos(ang), -0.20 * (1.0 - t) - 0.05, 0.49 * sin(ang)))
        # Handle axis points forward/back (-Y/+Y) so palm faces down/inward naturally
        h_axis = Vector((0.0, 1.0, 0.0))
        pole_l = Vector((0.20, 0.85, -0.45))
        poser.set_clavicle("L", lift_deg=lerp(0.0, 12.0, t))
        poser.pose_arm_grip(
            "L", hl, h_axis, pole_l,
            palm_face_world=Vector((-0.5, 0.0, -0.86)),
            bar_radius=0.0155, wrist_extension_deg=0.0,
        )
        # Off-hand (Right) rests cleanly at side/hip
        poser.pose_arm_relaxed("R", Vector((-0.24, -0.04, 0.86)), Vector((-0.65, 0.45, -0.20)))

        # Orient D-handle with ring pointing back toward low pulley
        pull_dir = (pulley_w - hl).normalized()
        orient_prop_to_handle(d_handle, hl, h_axis, up_hint=pull_dir, frame=fr)
        ring_w = hl + pull_dir * 0.115
        pf.place_tube(cable, pulley_w, ring_w, frame=fr)
        _move_stack(mover, t, travel=0.28, frame=fr)
        poser.keyframe_all(fr)

    # Clean front view matching reference!
    setup_camera_and_lights(scene, (0.12, -3.55, 1.18), (-0.05, 0.0, 0.96), lens=58.0, key_offset=(1.6, -2.0, 2.2), key_energy=135.0)


def build_ex_0200(scene, rig):
    """ex_0200: 绳索下压（绳附件） (Cable Rope Triceps Pushdown)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, pulley_w = make_cable_tower(pf, loc=(0.0, -1.18, 0.0), pulley_z=1.94, height=2.10)
    rope = make_rope_attachment(pf, "Rope")
    cable = pf.tube_unit("MainCable", radius=0.0038, mat="cable")

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = hands up near chest, 1 = pushed down & flared beside thighs
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.05, 0.88), pitch_deg=11.0)
        poser.set_spine(flex_x_deg=6.0, head_pitch_deg=-10.0)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.19, 0.02, 0.072), (sx * 0.20, -0.28, 0.48))

        hl = Vector((0.10, -0.35, 1.24)).lerp(Vector((0.23, -0.24, 0.82)), t)
        hr = Vector((-0.10, -0.35, 1.24)).lerp(Vector((-0.23, -0.24, 0.82)), t)
        apex = Vector((0.0, lerp(-0.46, -0.35, t), lerp(1.40, 0.98, t)))

        for side, sx, hpos in (("L", 1.0, hl), ("R", -1.0, hr)):
            rope_dir = (hpos - apex).normalized()
            # Elbows stay pinned close to ribs!
            pole = Vector((sx * 0.28, 0.92, -0.25))
            poser.pose_arm_grip(
                side, hpos, rope_dir, pole,
                palm_face_world=Vector((-sx * 0.90, 0.0, -0.40)),
                bar_radius=0.0155, wrist_extension_deg=0.0,
            )
        update_rope_attachment(pf, rope, apex, hl, hr, frame=fr)
        pf.place_tube(cable, pulley_w, apex, frame=fr)
        _move_stack(mover, t, travel=0.25, frame=fr)
        poser.keyframe_all(fr)

    setup_camera_and_lights(scene, (2.65, -1.65, 1.45), (0.0, -0.45, 1.02), lens=54.0, key_offset=(1.8, -1.4, 2.3), key_energy=135.0)


def build_ex_0194(scene, rig):
    """ex_0194: 绳索过顶肱三头肌伸展（绳附件） (Cable Overhead Triceps Extension w/ Rope)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    # Tower behind athlete at +Y, facing -Y toward athlete's back
    _, mover, _ = make_cable_tower(pf, loc=(0.0, 1.12, 0.0), pulley_z=1.18, height=2.05)
    bpy.data.objects["CableTower / root"].rotation_euler = Euler((0.0, 0.0, radians(180.0)), "XYZ")
    pulley_w = Vector((0.0, 0.74, 1.18))
    rope = make_rope_attachment(pf, "Rope")
    cable = pf.tube_unit("MainCable", radius=0.0038, mat="cable")

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = hands behind head (stretched), 1 = extended high overhead-forward
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.0, 0.88), pitch_deg=14.0)
        poser.set_spine(flex_x_deg=5.0, head_pitch_deg=-10.0)
        # Staggered athletic stance for stability
        poser.pose_leg("L", (0.18, -0.18, 0.072), (0.18, -0.45, 0.48))
        poser.pose_leg("R", (-0.18, 0.14, 0.072), (-0.18, -0.15, 0.48))

        hl = Vector((0.145, 0.09, 1.54)).lerp(Vector((0.15, -0.24, 1.80)), t)
        hr = Vector((-0.145, 0.09, 1.54)).lerp(Vector((-0.15, -0.24, 1.80)), t)
        apex = Vector((0.0, lerp(0.28, 0.02, t), lerp(1.38, 1.62, t)))

        for side, sx, hpos in (("L", 1.0, hl), ("R", -1.0, hr)):
            rope_dir = (hpos - apex).normalized()
            # Elbows stay high pointing forward-up beside head
            pole = Vector((sx * 0.35, -0.70, 0.65))
            poser.set_clavicle(side, lift_deg=14.0, forward_deg=6.0)
            poser.pose_arm_grip(
                side, hpos, rope_dir, pole,
                palm_face_world=Vector((-sx * 0.85, 0.0, 0.45)),
                bar_radius=0.0155, wrist_extension_deg=0.0,
            )
        update_rope_attachment(pf, rope, apex, hl, hr, frame=fr)
        pf.place_tube(cable, pulley_w, apex, frame=fr)
        _move_stack(mover, t, travel=0.26, frame=fr)
        poser.keyframe_all(fr)

    setup_camera_and_lights(scene, (2.35, -2.10, 1.55), (0.0, 0.25, 1.10), lens=52.0, key_offset=(1.6, -1.6, 2.4), key_energy=135.0)


def build_ex_0199(scene, rig):
    """ex_0199: 绳索下压（直臂）v.2 (Straight-Arm Cable Pulldown)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, pulley_w = make_cable_tower(pf, loc=(0.0, -1.32, 0.0), pulley_z=1.94, height=2.12)
    bar = make_straight_bar(pf, "StraightBar", width=0.62)
    cable = pf.tube_unit("MainCable", radius=0.0038, mat="cable")

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = arms straight out in front, 1 = swept down to thighs
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.08, 0.87), pitch_deg=18.0)
        poser.set_spine(flex_x_deg=6.0, head_pitch_deg=-12.0)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.19, 0.04, 0.072), (sx * 0.20, -0.26, 0.48))

        # Circular sweep around shoulder pivot (~(±0.20, -0.10, 1.30), radius 0.48m)
        ang = lerp(radians(22.0), radians(-64.0), t)
        bar_y = -0.10 - 0.48 * cos(ang)
        bar_z = 1.30 + 0.48 * sin(ang)
        bar_c = Vector((0.0, bar_y, bar_z))
        orient_prop_to_handle(bar, bar_c, Vector((1.0, 0.0, 0.0)), up_hint=(pulley_w - bar_c).normalized(), frame=fr)

        for side, sx in (("L", 1.0), ("R", -1.0)):
            hpos = bar_c + Vector((sx * 0.22, 0.0, 0.0))
            pole = Vector((sx * 0.30, 0.25, -0.90))  # Almost straight arms, slight soft elbow bend
            poser.set_clavicle(side, lift_deg=lerp(8.0, -2.0, t))
            poser.pose_arm_grip(
                side, hpos, Vector((sx, 0.0, 0.0)), pole,
                palm_face_world=Vector((0.0, -sin(ang), -cos(ang))),
                bar_radius=0.0155, wrist_extension_deg=0.0,
            )
        pf.place_tube(cable, pulley_w, bar_c + Vector((0, 0, 0.022)), frame=fr)
        _move_stack(mover, t, travel=0.30, frame=fr)
        poser.keyframe_all(fr)

    # Rear-side 3/4 view showing lats/upper-back + triceps clearly!
    setup_camera_and_lights(scene, (2.65, 1.45, 1.55), (0.0, -0.45, 1.04), lens=54.0, key_offset=(1.6, 1.4, 2.3), key_energy=135.0)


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
            poser.pose_leg(side, (sx * 0.16, -0.34, 0.072), (sx * 0.16, -0.36, 0.54))

        bar_c = Vector((0.0, lerp(-0.08, -0.14, t), lerp(1.52, 1.14, t)))
        orient_prop_to_handle(lat_bar, bar_c, Vector((1.0, 0.0, 0.0)), up_hint=Vector((0, 0, 1)), frame=fr)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            # Grip on the angled outer drops of the pro lat bar (within true arm reach!)
            hpos = bar_c + Vector((sx * 0.37, 0.0, -0.042))
            drop_ax = Vector((sx * 0.94, 0.0, -0.34)).normalized()
            pole = Vector((sx * 0.78, 0.25, -0.58))
            poser.set_clavicle(side, lift_deg=lerp(14.0, -2.0, t))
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
                side, (sx * 0.14, -0.78, 0.30), (sx * 0.16, -0.35, 0.62),
                foot_forward_world=(0.0, -0.50, 0.86), foot_up_world=(0.0, 0.86, 0.50),
            )

        bar_c = Vector((0.0, lerp(-0.56, -0.10, t), lerp(0.84, 0.94, t)))
        orient_prop_to_handle(row_bar, bar_c, Vector((1.0, 0.0, 0.0)), up_hint=Vector((0, 0, 1)), frame=fr)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            hpos = bar_c + Vector((sx * 0.33, 0.0, 0.0))
            pole = Vector((sx * 0.85, 0.45, -0.15))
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
    # Two overhead side pulleys & twin D-handles alternating L <-> R
    pulley_l = pulley_w + Vector((0.26, 0.0, 0.0))
    pulley_r = pulley_w + Vector((-0.26, 0.0, 0.0))
    pf.box("LatStation / twin_bar", (0.62, 0.06, 0.055), (0.0, pulley_w.y, pulley_w.z + 0.06), mat="frame")
    dh_l = make_d_handle(pf, "DHandle.L")
    dh_r = make_d_handle(pf, "DHandle.R")
    cab_l = pf.tube_unit("Cable.L", radius=0.0038, mat="cable")
    cab_r = pf.tube_unit("Cable.R", radius=0.0038, mat="cable")

    for fr in range(1, TOTAL_FRAMES + 1):
        # Smooth alternating phases: L and R are 180 deg out of phase!
        ph = (fr - 1) / float(TOTAL_FRAMES)
        t_l = 0.5 * (1.0 - cos(2.0 * pi * ph))
        t_r = 0.5 * (1.0 - cos(2.0 * pi * ((ph + 0.5) % 1.0)))
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.08, 0.56), pitch_deg=-8.0)
        poser.set_spine(flex_x_deg=-2.0, side_y_deg=lerp(-4.0, 4.0, t_l))
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.16, -0.34, 0.072), (sx * 0.16, -0.36, 0.54))

        for side, sx, t_arm, dh, cab, pul in (
            ("L", 1.0, t_l, dh_l, cab_l, pulley_l),
            ("R", -1.0, t_r, dh_r, cab_r, pulley_r),
        ):
            hpos = Vector((sx * lerp(0.28, 0.34, t_arm), lerp(-0.06, -0.10, t_arm), lerp(1.50, 1.08, t_arm)))
            pole = Vector((sx * 0.72, 0.30, -0.62))
            poser.set_clavicle(side, lift_deg=lerp(14.0, -2.0, t_arm))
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
    """ex_2318: 固定器械肩推 v.3 (Lever Shoulder Press)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, arms = make_lever_press_frame(pf, "ShoulderPress", stack_loc=(0.0, 0.92, 0.0), pivot_loc=(0.0, 0.44, 1.38), seat_z=0.45, back_rot=(80, 0, 0))

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.0, 0.54), pitch_deg=-10.0)
        poser.set_spine(flex_x_deg=-2.0, head_pitch_deg=6.0)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.19, -0.44, 0.072), (sx * 0.20, -0.42, 0.54))

        hl = Vector((0.35, -0.10, 1.18)).lerp(Vector((0.23, -0.06, 1.57)), t)
        hr = Vector((-0.35, -0.10, 1.18)).lerp(Vector((-0.23, -0.06, 1.57)), t)
        for side, sx, hpos in (("L", 1.0, hl), ("R", -1.0, hr)):
            pole = Vector((sx * 0.72, -0.15, -0.68))
            poser.set_clavicle(side, lift_deg=lerp(2.0, 14.0, t))
            poser.pose_arm_grip(
                side, hpos, Vector((sx, 0.0, 0.0)), pole,
                palm_face_world=Vector((0.0, -0.98, 0.18)),
                bar_radius=0.016, wrist_extension_deg=2.0,
            )
        update_lever_press_arms(pf, arms, hl, hr, Vector((1, 0, 0)), Vector((-1, 0, 0)), frame=fr)
        _move_stack(mover, t, travel=0.26, frame=fr)
        poser.keyframe_all(fr)

    setup_camera_and_lights(scene, (2.25, -2.25, 1.55), (0.0, 0.22, 1.02), lens=54.0, key_offset=(1.6, -1.6, 2.3), key_energy=135.0)


def build_ex_0602(scene, rig):
    """ex_0602: 固定器械坐姿反向飞鸟 (Lever Seated Reverse Fly)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    # Athlete sits FACING the chest pad (pad at y=-0.22, stack behind pad at y=-0.95)
    _, mover, arms = make_pec_deck_frame(pf, "ReverseFly", stack_loc=(0.0, -0.98, 0.0), seat_z=0.46, facing_pad=True)

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = hands forward in front of chest pad, 1 = swept wide & back
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.04, 0.55), pitch_deg=6.0)
        poser.set_spine(flex_x_deg=2.0, head_pitch_deg=-4.0)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.20, -0.34, 0.072), (sx * 0.22, -0.36, 0.54))

        # Horizontal arc around shoulders (radius 0.42m -> 100% locked grip with natural soft elbow)
        ang = lerp(radians(76.0), radians(-2.0), t)
        hl = Vector((0.18 + 0.42 * cos(ang), -0.06 - 0.42 * sin(ang), 1.14))
        hr = Vector((-0.18 - 0.42 * cos(ang), -0.06 - 0.42 * sin(ang), 1.14))
        for side, sx, hpos in (("L", 1.0, hl), ("R", -1.0, hr)):
            # Vertical handles! Knuckle line runs vertically (-Z) -> palm faces inward (-sx)
            pole = Vector((sx * 0.55, 0.80, -0.15))
            poser.set_clavicle(side, lift_deg=2.0, forward_deg=lerp(10.0, -10.0, t))
            poser.pose_arm_grip(
                side, hpos, Vector((0.0, 0.0, -1.0)), pole,
                palm_face_world=Vector((-sx * sin(ang), -cos(ang), 0.0)),
                bar_radius=0.016, wrist_extension_deg=0.0,
            )
        update_pec_deck_arms(pf, arms, hl, hr, frame=fr)
        _move_stack(mover, t, travel=0.26, frame=fr)
        poser.keyframe_all(fr)

    # Rear-3/4 view matching reference showing rear delts, traps, upper-back!
    setup_camera_and_lights(scene, (2.35, 2.15, 1.65), (0.0, -0.28, 0.96), lens=52.0, key_offset=(1.6, 1.6, 2.3), key_energy=135.0)


def build_ex_0596(scene, rig):
    """ex_0596: 固定器械坐姿飞鸟 (Lever Seated Pec Fly)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, arms = make_pec_deck_frame(pf, "SeatedFly", stack_loc=(0.0, 0.86, 0.0), seat_z=0.46, facing_pad=False)

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = wide open, 1 = squeezed together in front of chest
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.02, 0.55), pitch_deg=-8.0)
        poser.set_spine(flex_x_deg=-2.0, head_pitch_deg=4.0)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.19, -0.44, 0.072), (sx * 0.20, -0.42, 0.54))

        ang = lerp(radians(6.0), radians(78.0), t)
        hl = Vector((0.16 + 0.42 * cos(ang), -0.06 - 0.42 * sin(ang), 1.12))
        hr = Vector((-0.16 - 0.42 * cos(ang), -0.06 - 0.42 * sin(ang), 1.12))
        for side, sx, hpos in (("L", 1.0, hl), ("R", -1.0, hr)):
            pole = Vector((sx * 0.65, 0.65, -0.25))
            poser.set_clavicle(side, lift_deg=0.0, forward_deg=lerp(-8.0, 10.0, t))
            poser.pose_arm_grip(
                side, hpos, Vector((0.0, 0.0, -1.0)), pole,
                palm_face_world=Vector((-sx * sin(ang), -cos(ang), 0.0)),
                bar_radius=0.016, wrist_extension_deg=0.0,
            )
        update_pec_deck_arms(pf, arms, hl, hr, frame=fr)
        _move_stack(mover, t, travel=0.26, frame=fr)
        poser.keyframe_all(fr)

    # Front-3/4 view matching reference showing chest & anterior deltoids!
    setup_camera_and_lights(scene, (2.15, -2.55, 1.55), (0.0, 0.18, 0.96), lens=54.0, key_offset=(1.6, -1.8, 2.3), key_energy=135.0)


def build_ex_1301(scene, rig):
    """ex_1301: 器械内侧胸推 (Machine Inner Chest Press)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, arms = make_lever_press_frame(pf, "ChestPress", stack_loc=(0.0, 0.92, 0.0), pivot_loc=(0.0, 0.42, 1.24), seat_z=0.45, back_rot=(80, 0, 0))

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = hands beside chest, 1 = pressed forward & converging inward
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.0, 0.54), pitch_deg=-10.0)
        poser.set_spine(flex_x_deg=-2.0, head_pitch_deg=5.0)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.19, -0.44, 0.072), (sx * 0.20, -0.42, 0.54))

        hl = Vector((0.34, -0.20, 1.08)).lerp(Vector((0.15, -0.52, 1.11)), t)
        hr = Vector((-0.34, -0.20, 1.08)).lerp(Vector((-0.15, -0.52, 1.11)), t)
        for side, sx, hpos in (("L", 1.0, hl), ("R", -1.0, hr)):
            pole = Vector((sx * 0.85, 0.35, -0.35))
            poser.set_clavicle(side, lift_deg=0.0, forward_deg=lerp(-8.0, 10.0, t))
            poser.pose_arm_grip(
                side, hpos, Vector((sx, 0.0, 0.0)), pole,
                palm_face_world=Vector((0.0, -0.25, -0.96)),
                bar_radius=0.016, wrist_extension_deg=2.0,
            )
        update_lever_press_arms(pf, arms, hl, hr, Vector((1, 0, 0)), Vector((-1, 0, 0)), frame=fr)
        _move_stack(mover, t, travel=0.26, frame=fr)
        poser.keyframe_all(fr)

    setup_camera_and_lights(scene, (2.25, -2.35, 1.55), (0.0, 0.18, 0.96), lens=54.0, key_offset=(1.6, -1.7, 2.3), key_energy=135.0)


def build_ex_0592(scene, rig):
    """ex_0592: 固定器械牧师凳弯举 (Lever Preacher Curl)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, parts = make_preacher_curl_machine(pf, seat_z=0.48)
    pivot, arm_l, arm_r, bar_l, bar_r, bar_mid = parts

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = arms extended down preacher pad, 1 = curled up toward shoulders
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.14, 0.56), pitch_deg=18.0)
        poser.set_spine(flex_x_deg=8.0, head_pitch_deg=-14.0)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_leg(side, (sx * 0.22, -0.30, 0.072), (sx * 0.24, -0.34, 0.56))

        # Arc centered around elbow pivot on preacher pad (y ≈ -0.30, z ≈ 0.82, radius ~0.27m)
        ang = lerp(radians(-36.0), radians(74.0), t)
        hy = -0.30 - 0.27 * cos(ang)
        hz = 0.82 + 0.27 * sin(ang)
        hl = Vector((0.20, hy, hz))
        hr = Vector((-0.20, hy, hz))
        for side, sx, hpos in (("L", 1.0, hl), ("R", -1.0, hr)):
            # Supinated underhand grip: index inward, pinky outward => handle_outward = (sx, 0, 0), palm faces UP/BACK!
            pole = Vector((sx * 0.18, -0.35, -0.92))
            poser.pose_arm_grip(
                side, hpos, Vector((sx, 0.0, 0.0)), pole,
                palm_face_world=Vector((0.0, sin(ang), cos(ang))),
                bar_radius=0.016, wrist_extension_deg=0.0,
            )
        # Update pivoting preacher curl bar
        p_mid = (hl + hr) * 0.5
        pf.place_tube(arm_l, pivot + Vector((0.30, 0, 0)), hl + Vector((0.08, 0, 0)), frame=fr)
        pf.place_tube(arm_r, pivot + Vector((-0.30, 0, 0)), hr + Vector((-0.08, 0, 0)), frame=fr)
        pf.place_tube(bar_l, hl + Vector((-0.07, 0, 0)), hl + Vector((0.08, 0, 0)), frame=fr)
        pf.place_tube(bar_r, hr + Vector((-0.08, 0, 0)), hr + Vector((0.07, 0, 0)), frame=fr)
        pf.place_tube(bar_mid, hr + Vector((0.06, 0, 0)), hl + Vector((-0.06, 0, 0)), frame=fr)
        _move_stack(mover, t, travel=0.22, frame=fr)
        poser.keyframe_all(fr)

    setup_camera_and_lights(scene, (2.15, -2.15, 1.55), (0.0, -0.25, 0.88), lens=54.0, key_offset=(1.5, -1.6, 2.3), key_energy=135.0)


# ============================================================================
# FAMILY 4: LOWER-BODY MACHINES (4 exercises)
# ============================================================================

def build_ex_0585(scene, rig):
    """ex_0585: 固定器械腿伸展 (Lever Leg Extension)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, (pivot, lever, roller) = make_leg_extension_machine(pf, seat_z=0.56)

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = knees bent 90 deg, 1 = legs extended straight forward
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.08, 0.65), pitch_deg=-13.0)
        poser.set_spine(flex_x_deg=-2.0, head_pitch_deg=8.0)

        # Hands grip side handles stably
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_arm_grip(
                side, (sx * 0.25, -0.02, 0.53), Vector((0.0, -1.0, 0.0)),
                Vector((sx * 0.55, 0.70, -0.35)),
                palm_face_world=Vector((-sx, 0.0, 0.0)),
                bar_radius=0.0155, wrist_extension_deg=0.0,
            )

        # Shin swings around knee joint (y ≈ -0.28, z ≈ 0.58) from -90 deg (down) to -6 deg (horizontal)
        ang = lerp(radians(-88.0), radians(-8.0), t)
        shin_len = poser.lower_leg_len
        ank_y = -0.28 - shin_len * cos(ang)
        ank_z = 0.58 + shin_len * sin(ang)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            # Foot stays dorsiflexed perpendicular to shin
            shin_vec = Vector((0.0, -cos(ang), sin(ang))).normalized()
            foot_fwd = Vector((0.0, -sin(ang), -cos(ang))).normalized()
            poser.pose_leg(
                side, (sx * 0.14, ank_y, ank_z), (sx * 0.14, -0.50, 0.75),
                foot_forward_world=-foot_fwd, foot_up_world=-shin_vec,
            )

        # Update shin roller pad resting cleanly on lower shins (just above ankles)
        pad_c = Vector((0.0, -0.28 - (shin_len - 0.07) * cos(ang), 0.58 + (shin_len - 0.07) * sin(ang)))
        pad_c += Vector((0.0, -sin(ang), cos(ang))) * 0.085  # Sit cleanly on FRONT of shins
        pf.place_tube(lever, pivot + Vector((-0.24, 0, 0)), pad_c + Vector((-0.24, 0, 0)), frame=fr)
        pf.place_tube(roller, pad_c + Vector((-0.26, 0, 0)), pad_c + Vector((0.26, 0, 0)), frame=fr)
        _move_stack(mover, t, travel=0.26, frame=fr)
        poser.keyframe_all(fr)

    setup_camera_and_lights(scene, (2.25, -2.20, 1.55), (-0.15, -0.10, 0.78), lens=52.0, key_offset=(1.6, -1.6, 2.3), key_energy=135.0)


def build_ex_0586(scene, rig):
    """ex_0586: 固定器械俯卧腿弯举 (Lever Lying Leg Curl)"""
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    _, mover, (pivot, lever, roller) = make_prone_leg_curl_machine(pf)

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)  # 0 = legs straight back (+Y), 1 = ankles curled up toward glutes
        poser.reset_pose()
        # Lying prone face-down: pitch = +82 deg (head toward -Y, legs extending toward +Y!)
        poser.set_pelvis((0.0, 0.14, 0.65), pitch_deg=82.0)
        poser.set_spine(flex_x_deg=-10.0, head_pitch_deg=-52.0)

        # Hands hold front machine grips cleanly
        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_arm_grip(
                side, (sx * 0.24, -0.68, 0.38), Vector((sx, 0.0, 0.0)),
                Vector((sx * 0.65, 0.10, 0.70)),
                palm_face_world=Vector((0.0, 0.30, -0.95)),
                bar_radius=0.0155, wrist_extension_deg=0.0,
            )

        # Legs curl around knee pivot (y ≈ 0.56, z ≈ 0.53) from straight (+Y, -10 deg) up to curled (+105 deg)
        ang = lerp(radians(-10.0), radians(104.0), t)
        shin_len = poser.lower_leg_len
        ank_y = 0.56 + shin_len * cos(ang)
        ank_z = 0.53 + shin_len * sin(ang)
        for side, sx in (("L", 1.0), ("R", -1.0)):
            # Knee pole points DOWN (-Z) so knees bend UPWARD toward glutes!
            shin_vec = Vector((0.0, cos(ang), sin(ang))).normalized()
            foot_fwd = Vector((0.0, sin(ang), -cos(ang))).normalized()
            poser.pose_leg(
                side, (sx * 0.13, ank_y, ank_z), (sx * 0.13, 0.60, 0.05),
                foot_forward_world=foot_fwd, foot_up_world=-shin_vec,
            )

        # Ankle roller pad rests cleanly on BACK of lower calves/ankles
        pad_c = Vector((0.0, 0.56 + (shin_len - 0.06) * cos(ang), 0.53 + (shin_len - 0.06) * sin(ang)))
        pad_c += Vector((0.0, -sin(ang), cos(ang))) * 0.082
        pf.place_tube(lever, pivot + Vector((-0.24, 0, 0)), pad_c + Vector((-0.24, 0, 0)), frame=fr)
        pf.place_tube(roller, pad_c + Vector((-0.26, 0, 0)), pad_c + Vector((0.26, 0, 0)), frame=fr)
        _move_stack(mover, t, travel=0.26, frame=fr)
        poser.keyframe_all(fr)

    # Side-rear 3/4 view matching reference showing hamstrings & calves!
    setup_camera_and_lights(scene, (2.15, 1.48, 1.38), (-0.08, 0.08, 0.64), lens=50.0, key_offset=(1.8, 1.4, 2.3), key_energy=135.0)


def _build_hip_exercise(scene, rig, abduction=False):
    pf = PropFactory(scene)
    poser = BodyPoser(rig)
    name = "HipAbduction" if abduction else "HipAdduction"
    _, mover, sleds = make_hip_machine(pf, name=name, seat_z=0.52)

    for fr in range(1, TOTAL_FRAMES + 1):
        t = ease_cycle(fr, TOTAL_FRAMES)
        # Adduction: 0 = wide open -> 1 = squeezed closed; Abduction: 0 = closed -> 1 = pushed wide open
        open_amt = t if abduction else (1.0 - t)
        poser.reset_pose()
        poser.set_pelvis((0.0, 0.08, 0.61), pitch_deg=-14.0)
        poser.set_spine(flex_x_deg=-2.0, head_pitch_deg=8.0)

        for side, sx in (("L", 1.0), ("R", -1.0)):
            poser.pose_arm_grip(
                side, (sx * 0.26, 0.02, 0.50), Vector((0.0, -1.0, 0.0)),
                Vector((sx * 0.55, 0.70, -0.35)),
                palm_face_world=Vector((-sx, 0.0, 0.0)),
                bar_radius=0.0155, wrist_extension_deg=0.0,
            )

            # Thighs swing horizontally in XY plane around hips (±0.11, 0.08, 0.58)
            spread = lerp(radians(11.0), radians(42.0), open_amt)
            thigh_r = 0.40
            knee_x = sx * (0.11 + thigh_r * sin(spread))
            knee_y = 0.08 - thigh_r * cos(spread)
            ank_x = sx * (0.11 + (thigh_r + 0.04) * sin(spread))
            ank_y = 0.08 - (thigh_r + 0.04) * cos(spread)
            knee_w, ank_w = poser.pose_leg(
                side, (ank_x, ank_y, 0.17), (knee_x * 1.15, knee_y - 0.15, 0.72),
                foot_forward_world=(sx * sin(spread), -cos(spread), 0.0),
            )

            # Place thigh pad cleanly on OUTER thigh (abduction) or INNER thigh (adduction)
            piv, arm, drop, kpad, fbar = sleds[side]
            thigh_mid = Vector((sx * 0.11, 0.08, 0.58)).lerp(knee_w, 0.72)
            out_normal = Vector((sx * cos(spread), sin(spread), 0.0)).normalized()
            pad_offset = 0.115 if abduction else -0.105
            pad_pos = thigh_mid + out_normal * pad_offset
            kpad.location = pad_pos
            kpad.rotation_euler = Euler((0.0, 0.0, -sx * spread), "XYZ")
            kpad.keyframe_insert("location", frame=fr)
            kpad.keyframe_insert("rotation_euler", frame=fr)
            arm_tip = pad_pos + Vector((0, 0, -0.09))
            foot_c = ank_w + Vector((0, 0, -0.075))
            pf.place_tube(arm, piv, arm_tip, frame=fr)
            pf.place_tube(drop, arm_tip, foot_c, frame=fr)
            pf.place_tube(fbar, foot_c - out_normal * 0.08, foot_c + out_normal * 0.08, frame=fr)

        _move_stack(mover, t, travel=0.22, frame=fr)
        poser.keyframe_all(fr)

    if abduction:
        # Front-side 3/4 view showing BOTH wide leg spread AND lateral glute highlight clearly!
        setup_camera_and_lights(scene, (2.30, -1.35, 1.62), (0.0, -0.22, 0.76), lens=50.0, key_offset=(1.8, -1.4, 2.3), key_energy=135.0)
    else:
        # Front-3/4 view matching reference showing inner-thigh adductors!
        setup_camera_and_lights(scene, (2.05, -2.15, 1.55), (0.0, -0.22, 0.76), lens=52.0, key_offset=(1.6, -1.6, 2.3), key_energy=135.0)


def build_ex_0598(scene, rig):
    """ex_0598: 固定器械坐姿髋内收 (Lever Seated Hip Adduction)"""
    _build_hip_exercise(scene, rig, abduction=False)


def build_ex_0597(scene, rig):
    """ex_0597: 固定器械坐姿髋外展 (Lever Seated Hip Abduction)"""
    _build_hip_exercise(scene, rig, abduction=True)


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
        BUILDERS[key](scene, rig)
        if args.save_blends:
            bdir = out_dir / "blends"
            bdir.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(bdir / f"{key}.blend"))
        gif = render_exercise_outputs(scene, key, out_dir, stills_only=args.stills_only, still_px=args.still_px)
        if gif:
            print(f"  -> {gif.name}: {gif.stat().st_size:,} bytes", flush=True)
        else:
            print(f"  -> stills rendered for {key}", flush=True)


if __name__ == "__main__":
    main()
