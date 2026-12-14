"""Single scalar driver, sampled analytic IK, and rigid contact constraints."""

from math import cos, pi, radians

from hand_grip import _palm_frame_in_wrist_local
from mathutils import Matrix, Vector
from pulldown import drive, travel
from static_pose import solve_two_bone_ik
from studio import update

SIDES = (("L", 1), ("R", -1))


def signal(frame, alternating, balanced=False):
    if isinstance(balanced, tuple):
        return balanced[frame - 1]
    if balanced == "bench_pause":
        t = min(1, (frame - 1) / 38, max(0, (89 - frame) / 20))
        return (1 - cos(pi * t)) / 2
    if balanced == "knee_pause":
        # Controlled pull to below the knee, one-second pause and finish.
        def ease(x):
            return 0.5 - 0.5 * cos(pi * max(0, min(1, x)))

        return (
            0.31 * ease((frame - 1) / 12)
            + 0.69 * ease((frame - 43) / 16)
            - ease((frame - 62) / 27)
        )
    if balanced == "tempo":
        phase = (frame - 1) / 58 if frame <= 59 else max(0, min(1, (86 - frame) / 23))
        return (1 - cos(pi * phase)) / 2
    if balanced == "circuit":
        return (frame - 1) / 89 if frame != 90 else 0.0
    if balanced == "walk":
        return (frame - 1) / 89 if frame != 90 else 0.0
    if not alternating:
        if balanced:
            step = min(frame - 1, 37) if frame <= 46 else max(0, 83 - frame)
            return (1 - cos(pi * step / 37)) / 2
        return travel(frame)
    # Each half begins and ends at the extended pose, with a short handover.
    f = frame - 1
    if f < 44:
        return (1 - cos(2 * pi * f / 44)) / 2
    return -(1 - cos(2 * pi * (f - 44) / 45)) / 2


def wrist_goal(pose, factory, side, target):
    goal = factory.empty("IK wrist." + side)
    c = goal.constraints.new("CHILD_OF")
    c.target = target
    c.inverse_matrix = Matrix.Identity(4)
    c.use_rotation_x = c.use_rotation_y = c.use_rotation_z = False
    c.use_scale_x = c.use_scale_y = c.use_scale_z = False
    return goal


def lock(pose, factory, name):
    target = factory.empty("Locked " + name)
    target.matrix_world = pose.rig.matrix_world @ pose.pose[name].matrix
    c = pose.pose[name].constraints.new("COPY_TRANSFORMS")
    c.target = target
    c.name = "Static contact"
    return target


def bone_limits(pose, pushup):
    # Bounds in the MPFB local rest basis, including the differing palm setup
    # of open-hand and cylinder-grip exercises.
    limits = {
        "upperarm01": (115, 95, 150),
        "lowerarm01": (110, 70, 106),
        "wrist": (114, 94, 112) if pushup else (93, 84, 103),
        "upperleg01": (126, 80, 100),
        "lowerleg01": (136, 52, 62),
        "foot": (82, 55, 64),
    }
    for side, _ in SIDES:
        for prefix, bounds in limits.items():
            bone = pose.pose[prefix + "." + side]
            c = bone.constraints.new("LIMIT_ROTATION")
            c.name = "MPFB local motion envelope"
            c.owner_space = "LOCAL"
            c.euler_order = "XYZ"
            for axis, maximum in zip("xyz", bounds, strict=True):
                setattr(c, "use_limit_" + axis, True)
                setattr(c, "min_" + axis, -radians(maximum))
                setattr(c, "max_" + axis, radians(maximum))


def grip_axis(finger, grip, sign, lateral=0):
    """World index-to-pinky direction. In neutral, the palm faces medially."""
    f = finger.normalized()
    outward = Vector((sign, 0, 0))
    if grip == "neutral":
        if lateral:
            # Follow the frontal arc instead of rolling through a singularity
            # when the forearm crosses horizontal.
            axis = Vector((0, lateral, 0))
        else:
            axis = f.cross(-outward) * sign
    else:
        axis = -outward if grip == "supinated" else outward
    axis -= f * axis.dot(f)
    if axis.length < 1e-5:
        raise ValueError("Ambiguous dumbbell axis, specify a plane of travel")
    return axis.normalized()


def palm_rotation(rig, side, axis, finger, sign):
    u, v, w, _ = _palm_frame_in_wrist_local(rig, side)
    axis = axis.normalized()
    finger = (finger - axis * finger.dot(axis)).normalized()
    normal = axis.cross(finger) * sign
    return Matrix((axis, finger, normal)).transposed() @ Matrix((u, v, w))


def solve(pose, side, wrist, rotation, pole):
    sh = pose.bone_world_head("upperarm01." + side)
    elbow = solve_two_bone_ik(sh, wrist, pose.upper_arm_len, pose.lower_arm_len, pole)
    # The elbow hint can be parallel to the solved humerus. Project it off
    # the entire reach so the near-extension twist hint stays in the bend plane.
    reach = (wrist - sh).normalized()
    radial = elbow - sh
    bend = (radial - reach * radial.dot(reach)).normalized()
    pose._orient_arm_segments(side, sh, elbow, wrist, bend, rotation)
    return elbow


def pace_sequence(template, setup):
    """Allocate the existing 90 frames by angular distance, preserving quiet holds.

    Sample the analytic IK before installing any drivers. This changes only
    the time-to-travel curve, leaving the contacts and lift path invariant.
    The evaluated curves are still subject to the original per-frame checks.
    """
    import numpy as np

    keys = [
        prefix + "." + side
        for side, _ in SIDES
        for prefix in (
            "clavicle",
            "upperarm01",
            "upperarm02",
            "lowerarm01",
            "lowerarm02",
            "wrist",
        )
    ]
    rig = template.p.rig
    samples = np.linspace(0.0, 1.0, 140)
    rotations = []
    for t in samples:
        setup(float(t))
        rotations.append(
            [
                tuple(
                    (rig.matrix_world @ rig.pose.bones[k].matrix)
                    .to_quaternion()
                    .normalized()
                )
                for k in keys
            ]
        )
    q = np.asarray(rotations)
    dots = np.abs((q[1:] * q[:-1]).sum(axis=2))
    step = np.degrees(2 * np.arccos(np.clip(dots, 0.0, 1.0))).max(axis=1)
    cost = np.maximum(0.28, step / 17.0)
    cost = np.maximum(cost, np.convolve(cost, [0.21, 0.58, 0.21], mode="same"))
    at = np.r_[0.0, cost.cumsum()]
    at *= 89 / at[-1]
    times = np.interp(np.arange(90), at, samples)
    print(
        "Sequence timing",
        round(float(cost.sum()), 2),
        round(float(step.max()), 2),
        flush=True,
    )
    if hasattr(template, "poses"):
        template.poses = tuple(
            1 + round(float(np.interp((frame - 1) / 89, samples, at)))
            for frame in template.poses
        )
    # The terminal sample uses the exact same control value as the opening.
    return (*map(float, times[:-1]), 0.0)


def bind(scene, pose, body, factory, setup, goals, alternating, pushup, balanced=False):
    from corrective import elbow_delta

    control = factory.empty("Rep drive")
    control["travel"] = 0.0
    control.id_properties_ui("travel").update(min=-1.0 if alternating else 0.0, max=1.0)
    transforms = {}
    rig = pose.rig
    correction_knots = {0.0, 0.22, 0.4, 0.6, 0.78, 0.9, 1.0}
    owner = getattr(setup, "__self__", None)
    correction_knots.update(getattr(owner, "correction_times", ()))
    if alternating:
        correction_knots |= {-u for u in correction_knots}
    # The elbow correction operates in original topology. QA re-enables
    # the mask and samples the rendered subdivision surfaces.
    names = ("Hide helpers", "Subdivision")
    for name in names:
        body.modifiers[name].show_viewport = False
    if getattr(owner, "retime_sequence", False):
        owner.balanced = balanced = pace_sequence(owner, setup)
    values = sorted(
        {signal(f, alternating, balanced) for f in range(1, 91)} | correction_knots
    )
    corrections = {}

    def store(obj):
        for prop in ("location", "rotation_quaternion", "scale"):
            if prop == "rotation_quaternion" and obj.rotation_mode != "QUATERNION":
                continue
            v = getattr(obj, prop).copy()
            series = transforms.setdefault((obj, prop), [])
            if prop == "rotation_quaternion" and series and series[-1][1].dot(v) < 0:
                v.negate()
            series.append((u, v))

    for u in values:
        objects = setup(u)
        for obj in [rig, *rig.pose.bones, *objects]:
            store(obj)
        if u in correction_knots:
            corrections[u] = elbow_delta(body, pose)
            fold = getattr(getattr(setup, "__self__", None), "correct_fold", None)
            if fold:
                fold(body, pose, u, corrections[u])

    for name in names:
        body.modifiers[name].show_viewport = True
    basis = body.shape_key_add(name="Basis", from_mix=False)
    import numpy as np

    neutral = np.empty((len(basis.data), 3), np.float32)
    basis.data.foreach_get("co", neutral.ravel())
    for u, delta in corrections.items():
        sk = body.shape_key_add(name=f"Elbow fold {u:+.2f}", from_mix=False)
        sk.data.foreach_set("co", (neutral + delta).ravel())
        drive(
            sk,
            "value",
            None,
            control,
            table=[(k, float(k == u)) for k in sorted(corrections)],
        )
    for (obj, prop), samples in transforms.items():
        for dim in range(len(samples[0][1])):
            table = [(u, value[dim]) for u, value in samples]
            if max(v for _, v in table) - min(v for _, v in table) > 1e-8:
                drive(obj, prop, dim, control, table=table)
            else:
                getattr(obj, prop)[dim] = table[0][1]
    bone_limits(pose, pushup)
    for side, goal in goals.items():
        c = rig.pose.bones["wrist." + side].constraints.new("COPY_TRANSFORMS")
        c.target = goal
        c.name = "IK wrist from grip/contact"
    scene.frame_start, scene.frame_end = 1, 90
    scene.render.fps, scene.render.fps_base = 30, 1
    for f in range(1, 91):
        control["travel"] = signal(f, alternating, balanced)
        control.keyframe_insert(data_path='["travel"]', frame=f)
    for point in control.animation_data.action.fcurves[0].keyframe_points:
        point.interpolation = "LINEAR"
    if (
        balanced == "circuit"
        or getattr(getattr(setup, "__self__", None), "kind", None) == "barbell"
    ):
        scene.frame_set(38)
        scene.frame_set(89)
        if balanced == "circuit":
            scene.frame_set(90)
            update()
            scene.frame_set(45)
            update()
    scene.frame_set(1)
    update()
    return control
