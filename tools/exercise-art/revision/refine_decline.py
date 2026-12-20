"""Use the approved knee/instep fixture for all older decline-bench families."""

import numpy as np
from mathutils import Vector

from batch_templates import UpperDumbbells, bent_leg, unit
from freebody import spread_hand
from leg_lock import bench, fit_bolsters
from rigging import SIDES
from studio import update
from variants import patch


def lock_legs(t):
    # Same foot tilt and knee pole as the three plate-core demonstrations.
    t.ankle_targets = t.ankles
    for k, s in SIDES:
        bent_leg(t.p, k, t.ankles[k], unit(0.024 * s, -0.21, 1), -8, 0)
    update()


def fit(t):
    if not -30 <= t.params["bench_angle_deg"] < 0:
        raise ValueError("This attachment is only for a decline pad")
    if not hasattr(t, "fixed"):
        t.fixed = dict.fromkeys(("L", "R"), True)
    if not hasattr(t, "joint"):
        t.joint = lambda bone, side: t.p.bone_world_head(bone + "." + side)
    t.pos = lambda y, z: t.origin + t.m @ Vector((0, y, z))
    t.extra_contacts = getattr(t, "extra_contacts", {})
    bench(t)
    t.h = 0.075
    # Register the back on the face of the long pad before sizing either
    # roller. Fitting the foot against a horizontal pedestal is not equivalent.
    for _ in range(3):
        t.place(0)
        points = (patch(t, "trunk") - np.array(t.origin)) @ np.array(t.m)
        t.h += 0.001 - float(points[:, 2].min())
    t.place(0)
    fit_bolsters(t)


def install(ex, recipe, design):
    if ex.key == "decline-sit-up":
        from bench_mat import Decline

        original = Decline.place

        def setup(t):
            t.short = False
            for side, s in SIDES:
                spread_hand(t.p, side, s)
            fit(t)

        def place(t, u):
            original(t, u)
            if recipe.get("sit_angle"):
                hip = t.joint("upperleg01", "L")
                t.p.set_pelvis(t.pos(0, t.h), pitch_deg=t.tilt - 90 + recipe["sit_angle"] * u)
                t.rig.location += hip - t.joint("upperleg01", "L")
                update()
            lock_legs(t)

        Decline.setup, Decline.place = setup, place
    elif ex.key == "dumbbell-decline-crunch-behind-head":
        from compound import Decline

        load = Decline.shared_path
        boost = recipe.get("boost", 1.16)

        def setup(t):
            t.posture = "supine"
            t.angle = -90 + t.params["bench_angle_deg"]
            fit(t)

        def place(t, u):
            t.p.set_pelvis(t.pos(0, t.h), pitch_deg=t.angle)
            t.p.set_spine(flex_x_deg=39 * (0.061 + (boost - 0.061) * u), head_pitch_deg=11 + 5 * u * boost)
            lock_legs(t)

        def weight(t, sh, u):
            load(t, sh, 0.061 + (boost - 0.061) * u)

        Decline.setup, Decline.place, Decline.shared_path = setup, place, weight
    elif ex.motion in ("卧姿推举", "夹胸/飞鸟", "三头伸展"):
        original = UpperDumbbells.place

        def setup(t):
            t.posture = t.params["body_setup"]
            t.action = t.ex.motion
            t.position = t.params.get("arm_setup")
            t.variant = t.params.get("upper_variant", "standard")
            t.support = t.params["support"]
            t.axis = t.params.get("arm_path")
            t.angle = t.params["bench_angle_deg"] - 90
            t.floor_back = False
            if t.posture != "supine" or t.support != "bench_back":
                raise ValueError(ex.key)
            fit(t)

        def place(t, u):
            t.base_xyz = t.pos(0, t.h)
            original(t, u)
            lock_legs(t)

        UpperDumbbells.setup, UpperDumbbells.place = setup, place
    else:
        raise ValueError(ex.key)
