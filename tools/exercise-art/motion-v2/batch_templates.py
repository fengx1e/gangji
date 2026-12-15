"""Parameterized dumbbell drives for the first nine production batches."""

from math import cos, radians, sin

import numpy as np
from assemblies import RADIUS, THICKNESS, Equipment, orient_prop
from hand_grip import _palm_frame_in_wrist_local, apply_anatomical_grip
from mathutils import Euler, Matrix, Vector
from qa_check import geometry, segmentation
from rigging import SIDES, grip_axis, lock, palm_rotation, solve, wrist_goal
from studio import frame_camera, update

X = Vector((1, 0, 0))
UP = Vector((0, 0, 1))


def unit(x, y, z):
    return Vector((x, y, z)).normalized()


def ramp(u):
    return (1 - cos(np.pi * max(0, min(1, u)))) / 2


def stance_width(ex):
    return {
        "hip_width": 0.129,
        "shoulder_width": 0.166,
        "wide": 0.213,
        "sumo": 0.29,
        "staggered": 0.14,
        "split": 0.112,
        "kickstand": 0.118,
    }.get(ex.params.get("stance"), 0.15)


def pose_matrix(profile):
    return Matrix.Rotation(radians(profile), 3, "X")


class Dumbbells:
    kind = "dumbbell"
    balanced = True

    def __init__(self, scene, pose, body, ex):
        self.p, self.body, self.ex = pose, body, ex
        self.gear = Equipment(scene)
        self.pf = self.gear.factory
        self.params = ex.params
        if ex.asset_group != "dumbbells" or self.params["equipment"] != "dumbbell":
            raise ValueError("该模板当前只接哑铃资产组")
        self.mode = self.params["limb_mode"]
        self.alternating = self.mode == "alternating"
        self.sides = (
            ("L",) if self.mode == "unilateral" and not self.leg_motion else ("L", "R")
        )
        if getattr(self, "single_load", False):
            self.sides = ("L",)
        self.shared = getattr(self, "common_load", False) or (
            self.leg_motion
            and self.params.get("load_count") == 1
            and self.params.get("load_position") in ("goblet", "between_legs")
        )
        self.grip = ex.setting("grip", "crush" if self.shared else "neutral")
        if (
            self.grip not in ("neutral", "supinated", "pronated")
            and not self.shared
            and not hasattr(self, "handle_axis")
            and (
                ex.motion != "过头推举" or self.params.get("upper_variant") != "arnold"
            )
        ):
            raise ValueError("本装配尚无该合持或转腕握姿")
        expected = 1 if self.shared else len(self.sides)
        if ex.setting("load_count", expected) != expected:
            raise ValueError("当前持械件数需要另做握点")
        self.grip_offsets = {}
        self.width = stance_width(ex)
        self.ankles = {
            side: Vector((s * self.width, -0.034, 0.067)) for side, s in SIDES
        }
        self.chest_pad = None
        self.goals = {}
        self.foot_anchors = {}
        self.foot_floor = {s: 0.0 for s, _ in SIDES}
        self.fixed = dict.fromkeys(("L", "R"), True)
        self.p.reset_pose()
        self.p.rig.rotation_mode = "QUATERNION"
        self.setup()
        if self.shared:
            self.bell = self.gear.goblet(
                overhead=self.ex.motion in ("三头伸展", "仰卧上拉", "仰卧起坐"),
                opposing=self.params.get("stance") == "sumo",
            )
        for side in self.sides:
            if self.shared:
                # Cupped fingertips turn in above the rim. A cylindrical power
                # grip would drive the proximal phalanges through the plate.
                from hand_grip import CLOSED_GRIP_ANGLES_L

                angles = {
                    bone: (
                        flex * (0.42 if bone.startswith("finger1") else 0.29),
                        roll * 0.6,
                        spread * 0.6,
                    )
                    for bone, (flex, roll, spread) in CLOSED_GRIP_ANGLES_L.items()
                }
                apply_anatomical_grip(pose.rig, side, angles_override=angles)
                _, v, w, c = _palm_frame_in_wrist_local(pose.rig, side)
                self.grip_offsets[side] = c + v * 0.050 + w * 0.035
            else:
                self.gear.dumbbell(side, 0.084 if self.ex.motion == "前臂旋转" else 0)
                apply_anatomical_grip(pose.rig, side, RADIUS, style="pulldown")
            self.goals[side] = wrist_goal(
                pose, self.pf, side, self.gear.grips[side].target
            )
        self.sample(0)
        for side, _ in SIDES:
            if self.fixed[side]:
                anchor = lock(pose, self.pf, "foot." + side)
            else:
                anchor = self.pf.empty("Moving foot target." + side)
                anchor.rotation_mode = "QUATERNION"
                anchor.matrix_world = (
                    pose.rig.matrix_world @ pose.pose["foot." + side].matrix
                )
            self.foot_anchors[side] = anchor

    def setup(self):
        raise NotImplementedError

    def put_legs(self, ankles, tilts=None, *, knee_offsets=None):
        for side, sign in SIDES:
            tilt = 0 if tilts is None else radians(tilts[side])
            yaw = 0.12 * sign
            self.p.pose_leg(
                side,
                ankles[side],
                ((knee_offsets or {}).get(side, sign * 0.14), -1, 0.02),
                (yaw, -cos(tilt), -sin(tilt)),
                (0, -sin(tilt), cos(tilt)),
            )

    def calibrate_feet(self, pose_at_rest):
        # Calibrate independent foot skin anchors to the floor or tread.
        for _ in range(2):
            pose_at_rest()
            _, xyz = geometry(self.body)
            for side, s in SIDES:
                mask = (
                    (xyz[:, 0] * s > 0.03)
                    & (xyz[:, 2] < max(0.25, self.foot_floor[side] + 0.12))
                    & (abs(xyz[:, 1] - self.ankles[side].y) < 0.24)
                )
                if not mask.any():
                    raise ValueError(f"无法在 {side} 侧踏面定位脚部接触网格")
                self.ankles[side].z += self.foot_floor[side] - float(xyz[mask, 2].min())

    def hand_direction(self, fore, amount):
        return fore.normalized()

    def put_hand(self, side, sign, arm, fore, amount):
        p = self.p
        sh = p.bone_world_head("upperarm01." + side)
        el = sh + arm.normalized() * p.upper_arm_len
        wrist = el + fore.normalized() * p.lower_arm_len
        f = self.hand_direction(fore, amount)
        plane = 0
        if self.ex.motion == "夹胸/飞鸟":
            plane = -1
        elif (
            self.ex.motion == "反向飞鸟"
            or self.params.get("arm_path") == "lateral_lift"
        ):
            plane = 1
        axis = grip_axis(f, self.grip, sign, plane)
        if hasattr(self, "handle_axis"):
            axis = self.handle_axis(f, sign, amount, axis)
        elif self.grip == "rotating":
            axis = Matrix.Rotation(radians(sign * 180 * (1 - amount)), 3, f) @ axis
        axis = (axis - f * axis.dot(f)).normalized()
        rot = palm_rotation(p.rig, side, axis, f, sign)
        _, v, w, c = _palm_frame_in_wrist_local(p.rig, side)
        center = wrist + rot @ (c + v * 0.004 + w * (RADIUS + THICKNESS))
        item = self.gear.grips[side]
        tangent = f if abs(f.dot(axis)) < 0.999 else Vector((0, 1, 0))
        orient_prop(item.carrier, center, axis, tangent)
        solve(p, side, wrist, rot, el - sh)
        goal = self.goals[side]
        goal.location = wrist - center
        goal.rotation_mode = "QUATERNION"
        goal.rotation_quaternion = rot.to_quaternion()
        return item.carrier, goal

    def cup(self, side, sign):
        p = self.p
        g = self.gear.grips[side]
        point = g.target.matrix_world.translation
        basis = self.bell.matrix_world.to_quaternion()
        spread = (
            -0.16 if self.ex.motion in ("三头伸展", "仰卧上拉", "仰卧起坐") else 0.29
        )
        along = basis @ unit(sign * spread, 0, 1)
        tangent = basis @ Vector((0, -1, 0))
        if self.params.get("load_position") == "between_legs":
            along, tangent = unit(-sign * 0.29, 0, -1), Vector((0, 1, 0))
        rotation = palm_rotation(p.rig, side, tangent, along, sign)
        wrist = point - rotation @ self.grip_offsets[side]
        tuck = (
            getattr(self, "action", None) == "squat"
            and self.params.get("load_position") == "goblet"
        )
        pole = (sign * 0.24, -0.35, -1) if tuck else (sign * 0.44, -0.18, -1)
        if self.params.get("load_position") == "between_legs":
            pole = (sign * 1, -0.22, -0.28)
        solve(
            p,
            side,
            wrist,
            rotation,
            Vector(self.cup_pole(sign) if hasattr(self, "cup_pole") else pole),
        )
        goal = self.goals[side]
        goal.location = wrist - point
        goal.rotation_mode = "QUATERNION"
        goal.rotation_quaternion = rotation.to_quaternion()
        return goal

    def idle(self, side, sign):
        p = self.p
        sh = p.bone_world_head("upperarm01." + side)
        down = 0.26 if getattr(self, "posture", None) == "supine" else -0.449
        p.pose_arm_relaxed(
            side, sh + Vector((sign * 0.112, -0.044, down)), (sign * 0.7, 0.33, 0)
        )

    def sample(self, u):
        self.place(u)
        objects = []
        if self.shared:
            shoulders = (
                self.p.bone_world_head("upperarm01.L")
                + self.p.bone_world_head("upperarm01.R")
            ) / 2
            if hasattr(self, "shared_path"):
                self.shared_path(shoulders, u)
            elif self.params.get("load_position") == "between_legs":
                self.bell.location = shoulders + Vector(
                    (0, -0.345, -0.423)
                    if self.params.get("stance") == "sumo"
                    else (0, -0.385, -0.624)
                )
            elif getattr(self, "action", None) == "squat":
                self.bell.location = shoulders + Vector((0, -0.278, -0.139))
            else:
                self.bell.location = shoulders + Vector((0, -0.265, -0.209))
            update()
            objects.append(self.bell)
            objects.extend(self.cup(side, sign) for side, sign in SIDES)
        else:
            for side, sign in SIDES:
                if side not in self.sides:
                    self.idle(side, sign)
                    continue
                amount = (
                    max(0, sign * u)
                    if self.alternating and not self.leg_motion
                    else abs(u)
                )
                objects.extend(
                    self.put_hand(
                        side, sign, *self.arm_path(side, sign, amount), amount
                    )
                )
        for side, anchor in self.foot_anchors.items():
            if not self.fixed[side]:
                if hasattr(self, "ankle_targets"):
                    anchor.location = self.ankle_targets[side]
                else:
                    anchor.matrix_world = (
                        self.p.rig.matrix_world @ self.p.pose["foot." + side].matrix
                    )
                objects.append(anchor)
        update()
        return objects

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], self.foot_floor[side]

    def camera(self, scene):
        frame_camera(scene, (3.65, -4.2, 1.05), (0, -0.03, 0.86), 4.1, 67)


class SquatHinge(Dumbbells):
    leg_motion = True

    def setup(self):
        if self.ex.motion == "深蹲":
            if self.params["lower_variant"] != "squat" or self.params.get(
                "foot_contact"
            ) not in ("floor", "heel_block"):
                raise ValueError("深蹲需另做单腿或受限脚踝装配")
            if self.params.get("load_position") not in (
                "side",
                "front_rack",
                "goblet",
                "between_legs",
                "overhead",
            ):
                raise ValueError("深蹲需指定体侧、肩前、杯式或两腿间负重")
            self.action = "squat"
        else:
            action = self.params.get("lower_variant")
            if action not in ("hip_hinge", "rdl", "stiff_leg") or self.params.get(
                "stance"
            ) in ("single_leg", "cross_step"):
                raise ValueError(
                    "当前髋铰链仅支持对称双脚、双哑铃，不覆盖摆荡或交叉姿势"
                )
            self.action = action
        if self.params.get("tempo") or "tempo" in self.params.get("modifiers", []):
            self.balanced = "tempo"
        self.kickstand = self.params.get("stance") == "kickstand"
        if self.kickstand:
            self.ankles["L"].y = -0.102
            self.ankles["R"].y = 0.132
            self.ankles["R"].z = 0.106
        self.root_z = 0.835 if self.params.get("stance") == "sumo" else 0.865
        self.heel = self.params.get("foot_contact") == "heel_block"
        if self.heel:
            for side, step in SIDES:
                ankle = self.ankles[side]
                self.foot_floor[side] = 0.0
                self.pf.cyl(
                    "Heel plate." + side,
                    0.106,
                    0.033,
                    (ankle.x, ankle.y + 0.06, 0.0165),
                    mat="plate",
                )
        if self.params.get("support") not in ("none", "step", None):
            raise ValueError("未知脚部支撑")
        if self.params.get("support") == "step" and self.ex.motion == "髋铰链":
            self.gear.platform(0.10, -0.04, (0.65, 0.53))
            for side, _ in SIDES:
                self.foot_floor[side] = 0.1
                self.ankles[side].z += 0.1
            self.root_z += 0.10
        self.calibrate_feet(lambda: self.place(0))
        if self.action == "squat":
            for ankle in self.ankles.values():
                ankle.z += 0.005

    def place(self, u):
        if self.action == "squat":
            depth, pitch, back = 0.374, 22, 0.19
            if self.params.get("load_position") == "front_rack":
                depth, pitch, back = 0.372, 14, 0.173
            elif self.params.get("load_position") == "goblet":
                depth, pitch, back = 0.433, 28, 0.205
            elif self.params.get("load_position") == "overhead":
                pitch = 9
        else:
            depth, pitch, back = 0, 82, 0.192
            if self.params.get("support") == "step":
                pitch = 96
        self.p.set_pelvis(
            (0.035 if self.kickstand else 0, 0.033 + back * u, self.root_z - depth * u),
            pitch_deg=pitch * u,
        )
        if self.action != "squat":
            # Keep hip-ankle reach constant on the working leg as the pelvis rotates.
            fraction = {"stiff_leg": 0.99, "rdl": 0.978}.get(self.action, 0.97)
            reach = (self.p.upper_leg_len + self.p.lower_leg_len) * fraction
            delta = self.p.bone_world_head("upperleg01.L") - self.ankles["L"]
            self.p.rig.location.z += (
                reach**2 - delta.x**2 - delta.y**2
            ) ** 0.5 - delta.z
            update()
        self.p.set_spine(head_pitch_deg=-12 * u)
        if self.action != "squat":
            for side, sign in SIDES:
                tilt = 28 if side == "R" and self.kickstand else 0
                bent_leg(
                    self.p, side, self.ankles[side], unit(0.09 * sign, -1, 0), tilt
                )
            return
        for side, sign in SIDES:
            spread = 0.65 if self.shared else 0.22
            bent_leg(
                self.p,
                side,
                self.ankles[side],
                unit(sign * spread, -1, 0),
                13 if self.heel else 0,
                0.73 if self.params.get("stance") == "sumo" else 0.10,
            )

    def camera(self, scene):
        if self.params.get("load_position") == "overhead":
            frame_camera(scene, (3.8, -4.5, 1.4), (0, 0, 1.075), 4.65, 65)
        elif self.action == "squat" and self.shared:
            frame_camera(scene, (1.35, -5.45, 1.02), (0, -0.03, 0.86), 4.1, 67)
        elif (
            self.action == "squat" and self.params.get("load_position") == "front_rack"
        ):
            frame_camera(scene, (4.65, -3.05, 1.12), (0, -0.03, 0.86), 4.1, 67)
        elif self.kickstand:
            frame_camera(scene, (5.42, 1.36, 0.85), (0, -0.03, 0.86), 4.1, 67)
        elif self.action == "squat":
            super().camera(scene)
        else:
            frame_camera(scene, (4.7, -2.75, 1.42), (0, 0.02, 0.86), 3.94, 65)

    def hand_direction(self, fore, amount):
        if self.params.get("load_position") == "front_rack":
            return unit(fore.x, 0.56, 0.81)
        return fore.normalized()

    def arm_path(self, side, s, u):
        if self.params.get("load_position") == "overhead":
            return unit(s * 0.23, -0.08, 1), unit(s * 0.06, -0.02, 1)
        if self.params.get("load_position") == "front_rack":
            return unit(s * 0.51, -1, -0.87), unit(-s * 0.087, 0.112, 1)
        if self.action != "squat":
            if self.grip == "pronated":
                return unit(s * 0.32, -0.26 + 0.34 * u, -1), unit(
                    s * 0.10, -0.39 + 0.51 * u, -1
                )
            return unit(s * 0.29, -0.16 + 0.27 * u, -1), unit(
                s * 0.04, -0.30 + 0.5 * u, -1
            )
        spread = 0.36
        return unit(s * spread, -0.10, -1), unit(s * 0.13, -0.24, -1)


def bent_leg(p, side, ankle, pole, tilt, toe_out=0.10):
    """Use the bend plane for roll, even with horizontal thighs or deep knee flexion."""
    from static_pose import _set_limb_segment_slerp, solve_two_bone_ik

    hip = p.bone_world_head("upperleg01." + side)
    span = ankle - hip
    reach = 0.996 * (p.upper_leg_len + p.lower_leg_len)
    ankle = hip + span.normalized() * min(span.length, reach)
    knee = solve_two_bone_ik(hip, ankle, p.upper_leg_len, p.lower_leg_len, pole)
    left = pole.cross(span).normalized()
    for prefix, start, end in (("upperleg", hip, knee), ("lowerleg", knee, ankle)):
        up = (start - end).normalized()
        back = up.cross(left).normalized()
        rotation = Matrix((back.cross(up), back, up)).transposed()
        names = (prefix + "01." + side, prefix + "02." + side)
        _set_limb_segment_slerp(p.rig, names, start, end, rotation, rotation)
    name = "foot." + side
    yaw = toe_out if side == "L" else -toe_out
    foot = Matrix.Rotation(yaw, 3, "Z") @ pose_matrix(tilt)
    inv = p.rig.matrix_world.inverted()
    result = (inv.to_3x3() @ foot @ p.bones[name].matrix_local.to_3x3()).to_4x4()
    result.translation = inv @ ankle
    p.pose[name].matrix = result
    update()


class Lunge(Dumbbells):
    leg_motion = True

    def __init__(self, scene, pose, body, ex):
        super().__init__(scene, pose, body, ex)
        if self.direction == "backward" and not self.shared:
            for side, target in self.foot_anchors.items():
                if self.fixed[side]:
                    continue
                constraint = pose.pose["foot." + side].constraints.new("COPY_LOCATION")
                constraint.name = "Rear foot contact"
                constraint.target = target
                constraint.owner_space = constraint.target_space = "WORLD"

    def setup(self):
        self.direction = self.params.get("step_direction")
        if self.direction not in ("none", "forward", "backward", "lateral"):
            raise ValueError("交叉与行进弓步需要独立的步态")
        self.front_lift = self.params.get("foot_contact") == "front_on_step"
        self.rear_lift = self.params.get("foot_contact") == "rear_on_bench"
        if self.rear_lift:
            raise ValueError("后脚背垫高仍需专用足背约束")
        if self.alternating and self.front_lift:
            raise ValueError("交替动作与单侧台阶支撑冲突")
        self.high_front = 0.15 if self.front_lift else 0
        if self.direction == "lateral":
            self.ankles = {
                side: Vector((s * 0.067, -0.034, 0.067)) for side, s in SIDES
            }
        if self.front_lift:
            self.gear.platform(self.high_front, -0.39, (0.265, 0.32), self.width)
        self.plant = {
            "L": Vector((self.width, -0.335, 0.067 + self.high_front)),
            "R": Vector((-self.width, 0.295, 0.101)),
        }
        if self.direction == "none":
            self.ankles = {k: v.copy() for k, v in self.plant.items()}
        else:
            self.fixed["R" if self.direction == "backward" else "L"] = False
            if self.alternating:
                self.fixed = dict.fromkeys(self.fixed, False)
        self.foot_floor["L"] = self.high_front
        self.calibrate_feet(lambda: self.place(0))
        if self.front_lift:
            self.ankles["L"].z += 0.004

    def steps(self, u):
        amount = abs(u)
        moving = "L" if self.direction in ("forward", "lateral") else "R"
        if u < 0:
            moving = "R" if moving == "L" else "L"
        pos = {k: v.copy() for k, v in self.ankles.items()}
        tilts = dict.fromkeys(self.ankles, 0.0)
        if self.direction == "none":
            tilts["R"] = 15
            return pos, tilts, 0, None
        part = ramp(amount / 0.45)
        shift = -0.66 if self.direction == "forward" else 0.66
        if self.direction == "backward" and not self.shared:
            shift = 0.622
            tilts[moving] = 22 * part
            pos[moving].z += 0.058 * part
        loft = 0.075 * sin(np.pi * part)
        if self.direction == "lateral":
            pos[moving].x += (0.745 if moving == "L" else -0.745) * part
        else:
            pos[moving].y += shift * part
        pos[moving].z += loft
        return pos, tilts, loft, moving

    def place(self, u):
        amt = abs(u)
        pos, tilts, _, _ = self.steps(u)
        self.ankle_targets = pos
        dip = amt if self.direction == "none" else ramp((amt - 0.37) / 0.63)
        mid = (pos["L"].y + pos["R"].y) / 2
        split = self.direction == "none"
        opening = 1 if split else ramp(amt / 0.45)
        side_step = self.direction == "lateral"
        lateral = (
            (0.365 * opening + 0.255 * dip) * (1 if u >= 0 else -1) if side_step else 0
        )
        start = (
            0.790
            if split
            else 0.868
            - (0.10 if self.direction == "backward" and self.shared else 0.087)
            * opening
        )
        bottom = 0.613 if side_step else 0.491
        if self.front_lift:
            bottom = 0.427
        self.p.set_pelvis(
            (
                lateral,
                mid + 0.011,
                start + (bottom - start) * dip + self.high_front * (0.40 - 0.25 * dip),
            ),
            pitch_deg=(25 if side_step else 6) * dip,
        )
        for side, sign in SIDES:
            pole = unit(sign * (0.52 if side_step else 0.065), -1, 0)
            bent_leg(self.p, side, pos[side], pole, tilts[side])

    def foot_measurements(self, u, side):
        _, _, loft, moving = self.steps(u)
        return self.foot_anchors[side], loft if moving == side else self.foot_floor[
            side
        ]

    def arm_path(self, side, s, u):
        if self.direction == "lateral":
            return unit(s * 0.21, -0.64, -1), unit(-s * 0.18, -0.86, -1)
        return unit(s * 0.25, 0.06, -1), unit(s * 0.07, -0.15, -1)

    def camera(self, scene):
        if self.direction == "lateral":
            frame_camera(scene, (1.7, -5.3, 1.10), (0.25, 0, 0.86), 4.1, 67)
        else:
            frame_camera(
                scene,
                (5.4, -0.85, 0.44 if self.front_lift else 0.92),
                (0, -0.03, 0.86),
                4.1,
                67,
            )


def fit_reclining_seat(t):
    """Fit the front cushion and foot restraint to the posed V3 surface."""
    sub = t.body.modifiers["Subdivision"]
    old, sub.levels = sub.levels, sub.render_levels
    mesh, xyz = geometry(t.body)
    ids, _ = segmentation(t.body, mesh)
    sub.levels = old
    front = -0.167
    back = 0.093 if t.angle > -90 else 0.072
    y0 = (front + back) / 2

    def points(region):
        p = xyz[ids[region]]
        return p[
            (abs(p[:, 0]) < 0.179)
            & (p[:, 1] >= front - 0.005)
            & (p[:, 1] <= back + 0.005)
        ]

    rear = points("trunk")
    thighs = np.concatenate([points("leg." + s) for s, _ in SIDES])
    # Pick the flattest pad whose leading edge clears both hamstrings.
    for pitch in range(27):
        slope = np.tan(radians(pitch))
        seat_z = float((rear[:, 2] - slope * (rear[:, 1] - y0)).min()) - 0.00045
        if (thighs[:, 2] - slope * (thighs[:, 1] - y0)).min() >= seat_z - 0.00075:
            break
    else:
        raise ValueError("No stable pelvic support within seat tilt limits")
    normal = Vector((0, -sin(radians(pitch)), cos(radians(pitch))))
    t.hip_cushion = t.pf.pad(
        "Bench seat",
        (0.36, (back - front) / cos(radians(pitch)), 0.055),
        Vector((0, y0, seat_z)) - normal * 0.0275,
        (pitch, 0, 0),
    )
    # Each upright enters the underside of its pad, and the low rail joins
    # both bases. A single shaft carries the instep roller on decline setups.
    mount = t.chest_pad.location.copy()
    first_z = seat_z - 0.035
    front_rail = -0.467 if t.angle < -90 else y0
    rail = t.pf.box(
        "Bench rail",
        (0.058, mount.y - front_rail + 0.025, 0.054),
        (0, (mount.y + front_rail) / 2, 0.074),
    )
    t.bench_joints = []
    for name, pad, y, top in (
        ("Seat", t.hip_cushion, y0, first_z),
        ("Backrest", t.chest_pad, mount.y, mount.z - 0.01),
    ):
        bottom = t.pf.box(name + " base", (0.476, 0.091, 0.044), (0, y, 0.022))
        post = t.pf.box(
            name + " post", (0.061, 0.06, top - 0.026), (0, y, (top + 0.026) / 2)
        )
        t.bench_joints.extend(
            (
                (bottom, post, (0, y, 0.035)),
                (rail, post, (0, y, 0.074)),
                (pad, post, (0, y, top - 0.008)),
            )
        )
    if t.angle < -90:
        y = -0.53
        radius = 0.038
        feet = xyz[np.concatenate([ids["foot." + s] for s, _ in SIDES])]
        dy = feet[:, 1] - y
        ok = abs(dy) < radius
        z = float((feet[ok, 2] + np.sqrt(radius * radius - dy[ok] ** 2)).max()) + 0.0001
        t.ankle_roller = t.pf.cyl(
            "Decline ankle pad", radius, 0.58, (0, y, z), (0, 90, 0), mat="pad"
        )
        base = t.foot_floor["L"] - 0.015
        post = t.pf.box(
            "Roller upright", (0.043, 0.043, z - base), (0, y, (base + z) * 0.5)
        )
        strut = t.pf.box(
            "Tread strut",
            (0.056, 0.061, base - 0.058),
            (0, front_rail, (base + 0.058) * 0.5),
        )
        t.bench_joints.extend(
            (
                (rail, strut, (0, front_rail, 0.074)),
                (strut, t.decline_step, (0, front_rail, base - 0.01)),
                (post, t.decline_step, (0, y, base + 0.007)),
                (post, t.ankle_roller, (0, y, z - 0.009)),
            )
        )


class UpperDumbbells(Dumbbells):
    leg_motion = False

    def setup(self):
        self.posture = self.params["body_setup"]
        self.action = self.ex.motion
        self.position = self.params.get("arm_setup")
        self.variant = self.params.get("upper_variant", "standard")
        self.support = self.params["support"]
        self.axis = self.params.get("arm_path")
        self.angle = 0
        self.base_xyz = (0, 0.045, 0.869)
        if self.action == "肩部平举" and (
            self.axis not in ("lateral_lift", "anterior_lift", "scapular_lift")
            or any(
                x in self.params.get("modifiers", [])
                for x in ("press_to_tilt", "full_arc")
            )
        ):
            raise ValueError("当前抬臂只支持单平面至肩高")
        if self.action == "卧姿推举" and self.posture != "supine":
            raise ValueError("卧姿推举需要背部支撑")
        if self.action == "三头伸展" and self.variant not in (
            "standard",
            "kickback",
            "tate",
        ):
            raise ValueError("泰特推举需要肘部外展与前臂交叉约束")
        if self.action == "过头推举" and self.variant not in ("standard", "arnold"):
            raise ValueError("当前过头推举不支持阿诺德的动态转掌")
        if self.posture not in ("standing", "seated", "supine", "hinge"):
            raise ValueError("侧卧、坐地或俯卧推举需配套的支撑装配")
        if self.posture == "hinge":
            if self.variant != "kickback":
                raise ValueError("俯身装配仅用于肘伸后踢")
            self.angle = 61
            self.base_xyz = (0, 0.19, 0.84)
        if self.posture == "seated":
            self.base_xyz = (0, 0.10, 0.535)
            self.ankles = {s: Vector((sg * 0.147, -0.37, 0.067)) for s, sg in SIDES}
            self.angle = (
                (self.params.get("bench_angle_deg") or 83) - 90
                if self.support == "bench_back"
                else 2
            )
            if self.action == "弯举":
                if self.variant != "standard":
                    raise ValueError("集中及牧师凳弯举需要肘部固定装配")
                bench = self.params.get("bench_angle_deg")
                if bench is not None:
                    self.angle = bench - 90
            self.calibrate_feet(lambda: self.place(0))
            self.seat()
        elif self.posture == "supine":
            height = 0.0 if self.support == "floor_mat" else 0.425
            self.floor_back = self.support == "floor_mat"
            if self.support not in ("floor_mat", "bench_back"):
                raise ValueError("卧姿需要地面或训练凳")
            incline = self.params.get("bench_incline")
            grade = (
                0
                if incline in ("flat", None)
                else self.ex.setting("bench_angle_deg", 30)
            )
            self.angle = grade - 90
            self.base_xyz = (0, 0.04, height + 0.134)
            self.ankles = {s: Vector((sg * 0.175, -0.46, 0.067)) for s, sg in SIDES}
            if grade < 0:
                platform = 0.34
                self.decline_step = self.gear.platform(platform, -0.47, (0.53, 0.37))
                for s, _ in SIDES:
                    self.foot_floor[s] = platform
                    self.ankles[s].z += platform
            self.lie(height)
        else:
            if self.support != "none":
                raise ValueError("站姿与俯身装配未实现这个附加支撑")
            self.calibrate_feet(lambda: self.place(0))

    def place(self, u):
        self.p.set_pelvis(self.base_xyz, pitch_deg=self.angle)
        if self.params.get("arm_path") == "lateral_lift" and self.action == "肩部平举":
            self.p.set_pelvis(self.base_xyz, pitch_deg=10)
        self.p.set_spine(head_pitch_deg=-10 if self.posture == "hinge" else 0)
        if self.posture == "supine":
            # Retract at the base of the neck and counter-rotate the head.
            # Pitching the skull alone would put the chin up over the bench.
            self.head_supported = True
            tension = 20.25 if self.floor_back else 18.25
            for bone, angle in (
                ("neck01", -tension),
                ("neck02", -0.37 * tension),
                ("neck03", 0.46 * tension),
                ("head", 0.91 * tension - 4),
            ):
                self.p.pose[bone].rotation_quaternion = Euler(
                    (radians(angle), 0, 0), "XYZ"
                ).to_quaternion()
            update()
        if self.posture == "supine" and (self.floor_back or self.angle < -90):
            for side, sign in SIDES:
                bent_leg(self.p, side, self.ankles[side], unit(sign * 0.1, 0, 1), 0)
        else:
            self.put_legs(self.ankles)

    def idle(self, side, sign):
        if self.ex.motion == "过头推举" and self.posture == "standing":
            shoulder = self.p.bone_world_head("upperarm01." + side)
            reach = 0.988 * (self.p.upper_arm_len + self.p.lower_arm_len)
            self.p.pose_arm_relaxed(
                side, shoulder + Vector((sign * reach, 0, 0)), (0, 0.22, -1)
            )
            apply_anatomical_grip(self.p.rig, side, 0.009, style="pulldown")
            return
        if self.ex.motion == "三头伸展" and self.posture == "standing":
            hip = self.p.bone_world_head("upperleg01." + side)
            self.p.pose_arm_relaxed(
                side, hip + Vector((sign * 0.127, -0.064, 0.145)), (sign, 0.3, 0)
            )
            return
        if self.ex.motion == "卧姿推举" and self.grip == "neutral":
            shoulder = self.p.bone_world_head("upperarm01." + side)
            self.p.pose_arm_relaxed(
                side, shoulder + Vector((sign * 0.176, -0.5, -0.1)), (sign, 0, -0.4)
            )
        else:
            super().idle(side, sign)

    def put_hand(self, side, sign, arm, fore, amount):
        if self.ex.motion != "卧姿推举" or self.params.get("grip_width") != "narrow":
            return super().put_hand(side, sign, arm, fore, amount)
        # A squeeze press drives both inner plates along a shared vertical track.
        axis = Vector((0, -1, 0))
        rot = palm_rotation(self.p.rig, side, axis, UP, sign)
        _, v, w, c = _palm_frame_in_wrist_local(self.p.rig, side)
        shoulder = self.p.bone_world_head("upperarm01." + side)
        center = Vector(
            (sign * 0.049, shoulder.y - 0.16, shoulder.z + 0.29 + 0.27 * amount)
        )
        wrist = center - rot @ (c + v * 0.004 + w * (RADIUS + THICKNESS))
        item = self.gear.grips[side]
        orient_prop(item.carrier, center, axis, UP)
        solve(self.p, side, wrist, rot, Vector((sign * 1.36, -1, -0.15)))
        goal = self.goals[side]
        goal.location = wrist - center
        goal.rotation_mode = "QUATERNION"
        goal.rotation_quaternion = rot.to_quaternion()
        return item.carrier, goal

    def trunk_geometry(self):
        self.place(0)
        sub = self.body.modifiers["Subdivision"]
        old, sub.levels = sub.levels, sub.render_levels
        mesh, xyz = geometry(self.body)
        ids, _ = segmentation(self.body, mesh)
        sub.levels = old
        return xyz[ids["trunk"]]

    def seat(self):
        xyz = self.trunk_geometry()
        _, skin = geometry(self.body)
        eligible = (
            (np.abs(skin[:, 0]) < 0.205)
            & (skin[:, 1] > 0.015)
            & (skin[:, 1] < 0.325)
            & (skin[:, 2] > 0.30)
        )
        height = float(skin[eligible, 2].min() + 0.0005)
        pf = self.pf
        pf.pad("Seat cushion", (0.40, 0.30, 0.062), (0, 0.17, height - 0.031))
        pf.box(
            "Seat column", (0.065, 0.08, height - 0.07), (0, 0.17, (height - 0.07) / 2)
        )
        pf.box("Seat floor support", (0.49, 0.23, 0.045), (0, 0.17, 0.0225))
        if self.support == "bench_back":
            self.back_panel(xyz)

    def back_panel(self, xyz):
        p = self.p
        shoulder = (
            sum((p.bone_world_head("upperarm01." + s) for s, _ in SIDES), Vector()) / 2
        )
        direction = pose_matrix(self.angle) @ UP
        normal = pose_matrix(self.angle) @ Vector((0, -1, 0))
        center = shoulder - direction * 0.155
        q = xyz - np.asarray(center)
        ok = (abs(q @ np.asarray(direction)) < 0.22) & (abs(q[:, 0]) < 0.147)
        allowance = -0.0016 if self.posture == "supine" else 0.0008
        center += normal * float((q[ok] @ np.asarray(normal)).min() + allowance)
        # Keep the lumbar end and the mount fixed. A reclining pad must
        # extend beyond the shoulder blades to support the occiput.
        extension = 0.238 if self.posture == "supine" else 0
        self.chest_pad = self.pf.pad(
            "Backrest",
            (0.32, 0.46 + extension, 0.060),
            center - normal * 0.030 + direction * (extension / 2),
            rot=(self.angle + 90, 0, 0),
        )
        if self.posture != "supine":
            self.pf.box(
                "Backrest column",
                (0.055, 0.065, max(0.10, center.z - 0.41)),
                (0, center.y + 0.075, max(0.08, (center.z + 0.39) / 2)),
            )

    def lie(self, height):
        if self.angle > -89:
            self.base_xyz = (
                0,
                0.04,
                height + 0.031 if self.angle < -45 else height + 0.043,
            )
        xyz = self.trunk_geometry()
        if abs(self.angle + 90) > 1:
            self.back_panel(xyz)
        else:
            fit = float(xyz[:, 2].min())
            pos = list(self.base_xyz)
            pos[2] += height - fit + (0.0044 if self.support == "floor_mat" else 0.0007)
            self.base_xyz = tuple(pos)
            if self.support == "bench_back":
                self.chest_pad = self.pf.pad(
                    "Bench pad", (0.37, 0.95, 0.065), (0, 0.355, height - 0.0325)
                )
                for y in (0.035, 0.64):
                    self.pf.box(
                        "Bench support " + str(y),
                        (0.07, 0.09, height - 0.066),
                        (0, y, (height - 0.066) / 2),
                    )
                    self.pf.box(
                        "Bench foot " + str(y), (0.43, 0.09, 0.045), (0, y, 0.0225)
                    )
        self.calibrate_feet(lambda: self.place(0))
        if self.floor_back:
            for ankle in self.ankles.values():
                ankle.z += 0.005
        if self.angle < -90:
            for ankle in self.ankles.values():
                ankle.z += 0.0008
        if abs(self.angle + 90) > 1:
            self.place(0)
            fit_reclining_seat(self)

    def arm_path(self, side, s, u):
        if self.action == "卧姿推举":
            floor = self.support == "floor_mat"
            start = unit(s * 0.84, -0.49, -0.09 if floor else -0.20)
            if (
                self.grip == "neutral"
                and self.mode == "bilateral"
                and self.angle == -90
            ):
                start = unit(s * 0.48, -0.88, -0.16)
            end = unit(s * 0.33, -0.11, 0.94)
            return start.lerp(end, u), unit(-s * (0.19 + 0.08 * u), 0.035, 0.96)
        if self.action == "过头推举":
            if self.grip == "neutral":
                return unit(
                    s * (0.47 - 0.23 * u), -0.62 + 0.53 * u, -0.53 + 1.51 * u
                ), unit(-s * 0.12, -0.025, 0.99)
            if self.variant == "arnold":
                return unit(
                    s * (0.43 + 0.31 * sin(np.pi * u) - 0.10 * u),
                    -0.57 + 0.48 * u,
                    -0.57 + 1.50 * u,
                ), unit(-s * 0.11, -0.13 + 0.07 * u, 0.97)
            return unit(s * (0.82 - 0.50 * u), -0.20, -0.54 + 1.48 * u), unit(
                -s * 0.17, -0.06, 0.97
            )
        if self.action == "弯举":
            if self.angle < -20:
                if self.grip == "supinated":
                    angle = radians(23 + 104 * u)
                    return unit(s * 0.36, -0.205, -1), unit(
                        s * 0.026, -sin(angle), -cos(angle)
                    )
                angle = radians(21 + 113 * u)
                return unit(s * 0.385, -0.083, -1), unit(
                    -s * 0.08, -sin(angle), -cos(angle)
                )
            return unit(s * 0.34, -0.09, -1), unit(
                s * 0.04,
                -sin(radians(29 + (77 if self.grip == "supinated" else 86) * u)),
                -cos(radians(29 + (77 if self.grip == "supinated" else 86) * u)),
            )
        if self.action == "三头伸展":
            if self.variant == "kickback":
                return unit(s * 0.29, 0.96, -0.014), unit(
                    s * 0.19, sin(radians(-3 + 88 * u)), -cos(radians(-3 + 88 * u))
                )
            if self.posture == "supine":
                return unit(s * 0.40, 0.13, 0.91), unit(
                    s * 0.14, sin(radians(20 + 99 * u)), cos(radians(20 + 99 * u))
                )
            angle = radians(11 + 111 * u)
            upper = unit(-s * 0.036, 0.065, 1)
            flexion = unit(-s * 0.32, 1, 0)
            flexion = (flexion - upper * flexion.dot(upper)).normalized()
            return upper, upper * cos(angle) + flexion * sin(angle)
        angle = radians(33 + 55 * u)
        fore = radians(42 + 54 * u)
        if self.posture == "standing" and self.axis == "anterior_lift":
            return unit(
                s * 0.24, -sin(radians(15 + 73 * u)), -cos(radians(15 + 73 * u))
            ), unit(-s * 0.14, -sin(radians(21 + 75 * u)), -cos(radians(21 + 75 * u)))
        if self.axis == "lateral_lift":
            angle = radians(21 + 67 * u)
            fore = radians(5 + 75 * u)
        if self.axis == "anterior_lift":
            return unit(s * 0.38, -sin(angle), -cos(angle)), unit(
                s * 0.11, -sin(fore), -cos(fore)
            )
        return unit(s * sin(angle), -0.14, -cos(angle)), unit(
            s * sin(fore), -0.32, -cos(fore)
        )

    def camera(self, scene):
        if self.ex.motion == "三头伸展" and self.posture in ("standing", "seated"):
            frame_camera(
                scene,
                (4.2, 3.2, 1.25),
                (0, 0, 0.9 if self.posture == "seated" else 1.07),
                4.58,
                66,
            )
        elif self.ex.motion == "三头伸展" and self.posture == "hinge":
            frame_camera(scene, (4.8, 2.18, 1.07), (0, 0, 0.79), 4.05, 66)
        elif self.posture == "supine":
            height = 0.42 if self.floor_back else 0.77
            frame_camera(scene, (4.0, -2.7, 1.57), (0, 0.08, height), 3.9, 65)
        elif self.posture == "seated":
            view = (
                (0.26, -5.44, 1.22)
                if self.action == "弯举" and self.angle < -20
                else (3.45, -4.15, 1)
            )
            frame_camera(scene, view, (0, -0.04, 0.70), 3.8, 66)
        else:
            super().camera(scene)


def batch_constructor(motion):
    from dumbbell_motion import extra_template

    if motion == "弓步/分腿蹲":
        return Lunge
    if motion in ("深蹲", "髋铰链"):
        return SquatHinge
    if motion in ("卧姿推举", "过头推举", "三头伸展", "肩部平举", "弯举"):
        return UpperDumbbells
    return extra_template(motion)
