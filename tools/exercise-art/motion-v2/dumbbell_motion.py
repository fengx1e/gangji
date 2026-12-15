"""Dumbbell movements that reuse the standing, seated and bench assemblies."""

from math import cos, pi, radians, sin

from batch_templates import UpperDumbbells, ramp, unit
from mathutils import Vector
from rigging import SIDES
from studio import frame_camera
from upper import FreeUpper


class StrictCurl(UpperDumbbells):
    """Two-hand curls with stationary upper arms and a full shoulder finish."""

    def setup(self):
        if self.params.get("stance") == "shoulder_width":
            for side, s in SIDES:
                self.ankles[side].x = s * 0.19
        if self.params["body_setup"] == "prone":
            self.posture = "prone"
            self.angle = self.pitch = 90 - self.params["bench_angle_deg"]
            self.base_xyz = (0, 0.14, 0.84)
            self.ankles = {
                side: Vector((sign * 0.158, 0.078, 0.076)) for side, sign in SIDES
            }
            self.calibrate_feet(lambda: self.place(0))
            self.chest_pad = FreeUpper.bench(self)
        else:
            super().setup()

    def arm_path(self, side, s, u):
        if self.posture == "prone":
            upper = unit(s * 0.16, -0.045, -1)
            angle = radians(10 + 105 * u)
        elif self.grip == "pronated":
            upper = unit(s * 0.26, -0.35, -1)
            angle = radians(24 + 107 * u)
        else:
            upper = unit(s * (0.39 if self.posture == "seated" else 0.26), -0.224, -1)
            angle = radians(24 + 104 * u)
        spread = 0.10 if self.posture == "seated" else -0.11
        return upper, unit(
            s * (-0.31 if self.grip == "pronated" else spread) * (1 - u),
            -sin(angle),
            -cos(angle),
        )


class UpperArc(UpperDumbbells):
    def fly_height(self, p, ids):
        return {
            "handle_minus_shoulder_mm." + side: 1000
            * (
                self.gear.grips[side].carrier.matrix_world.translation.z
                - self.p.bone_world_head("upperarm01." + side).z
            )
            for side, _ in SIDES
        }

    def setup(self):
        posture = self.params["body_setup"]
        if self.ex.motion == "反向飞鸟" and posture == "seated":
            self.sample_metrics = self.fly_height
        if posture == "prone":
            self.posture = posture
            self.action = self.ex.motion
            self.support = self.params["support"]
            self.angle = self.pitch = 90 - self.params["bench_angle_deg"]
            self.base_xyz = (0, 0.14, 0.84)
            self.ankles = {
                side: Vector((sign * 0.158, 0.078, 0.076)) for side, sign in SIDES
            }
            self.calibrate_feet(lambda: self.place(0))
            self.chest_pad = FreeUpper.bench(self)
        elif posture == "hinge":
            self.action = self.ex.motion
            self.posture = posture
            self.angle = 73
            self.base_xyz = (0, 0.18, 0.805)
            self.calibrate_feet(lambda: self.place(0))
        else:
            super().setup()

    def camera(self, scene):
        if self.action == "耸肩" and self.posture == "prone":
            frame_camera(scene, (4.5, -3.1, 1.8), (0, -0.04, 0.86), 4.35, 67)
            return
        if self.action == "面拉":
            frame_camera(scene, (0.3, -5.0, 3.4), (0, -0.2, 0.75), 4.05, 66)
            return
        if self.action == "反向飞鸟" and self.posture == "seated":
            frame_camera(scene, (3.45, -4.0, 1.46), (0, -0.15, 0.65), 4.55, 67)
            return
        if self.action in ("反向飞鸟", "面拉", "耸肩"):
            z = 0.7 if self.posture == "seated" else 0.86
            frame_camera(
                scene,
                (1.76, 4.8, 3.3) if self.action == "反向飞鸟" else (3.3, 4.6, 1.70),
                (0, -0.04, z),
                4.35,
                67,
            )
        else:
            super().camera(scene)

    def place(self, u):
        super().place(u)
        if self.ex.motion == "耸肩":
            for side, _ in SIDES:
                self.p.set_clavicle(side, lift_deg=-3 + 18 * u, forward_deg=3 - 6 * u)
        elif self.ex.motion == "反向飞鸟" and self.posture == "seated":
            self.p.set_pelvis(self.base_xyz, pitch_deg=54)
            self.put_legs(self.ankles)

    def arm_path(self, side, s, u):
        if self.action == "耸肩":
            return unit(s * 0.32, 0.015, -1), unit(s * 0.12, -0.08, -1)
        if self.action == "直立划船":
            if self.params.get("target") == "upper_chest":
                return upright(s, u)[0], unit(
                    -s * (0.11 + 0.48 * u), -0.58, -1 + 0.82 * u
                )
            return upright(s, u)
        if self.action == "夹胸/飞鸟":
            angle = radians(2 + 89 * u)
            return unit(s * sin(angle), -0.07, cos(angle)), unit(
                s * sin(angle - 0.34), -0.16, cos(angle - 0.34)
            )
        if self.action == "面拉":
            return unit(s * (0.40 + 0.60 * u), -0.18, -1 + 1.41 * u), unit(
                -s * 0.34 * u, -0.10 - 0.89 * u, -1 + 1.18 * u
            )
        if self.grip == "pronated":
            return unit(s * (0.3 + 0.7 * u), 0.15 + u * 0.38, -1 + 1.63 * u), unit(
                -s * 0.04, -0.12 - 0.79 * u, -1 + 0.65 * u
            )
        angle = radians(16 + 71 * u)
        if self.posture == "seated":
            angle += radians(11.8 * u)
            return unit(s * sin(angle), 0.23, -cos(angle)), unit(
                s * sin(angle - 0.22), 0.14, -cos(angle - 0.22)
            )
        return unit(s * sin(angle), 0.11, -cos(angle)), unit(
            s * sin(angle - 0.22), -0.10, -cos(angle - 0.22)
        )


def upright(s, u):
    upper = unit(s * (0.27 + 0.73 * u), -0.22, -1 + 1.12 * u)
    fore = unit(-s * (0.11 + 0.48 * u), -0.58, -1 + 0.61 * u)
    return upper, fore


def lockout(s):
    return unit(s * 0.19, -0.075, 1), unit(-s * 0.11, 0, 1)


class DynamicPress(UpperDumbbells):
    def setup(self):
        self.sequence = self.params.get("phase_sequence", [])
        if self.sequence and self.sequence not in (
            ["squat", "overhead_press"],
            ["upright_row", "external_rotation", "overhead_press"],
            ["front_raise", "pullover"],
        ):
            raise ValueError("连续动作缺少转掌接铃或地面支撑的分段约束")
        super().setup()

    def place(self, u):
        super().place(u)
        if self.posture == "supine":
            return
        if self.action == "负重姿势保持":
            for side, _ in SIDES:
                self.p.set_clavicle(side, lift_deg=9 + u * 2)
            return
        if self.sequence and self.sequence[0] != "squat":
            return
        dip = sin(pi * ramp(u / (0.95 if self.sequence else 0.73)))
        depth = 0.379 if self.sequence else 0.115
        self.p.set_pelvis(
            (0, 0.045 + depth * 0.57 * dip, 0.869 - depth * dip),
            pitch_deg=depth * 52 * dip,
        )
        if self.sequence:
            from batch_templates import bent_leg

            for side, sign in SIDES:
                bent_leg(self.p, side, self.ankles[side], unit(0.22 * sign, -1, 0), 0)
            return
        self.put_legs(self.ankles)

    def arm_path(self, side, s, u):
        if self.action == "负重姿势保持":
            return lockout(s)
        if self.posture == "supine":
            a = radians(32.25 + 125.75 * u)
            return unit(s * (0.143 + 0.107 * u), -cos(a), sin(a)), unit(
                s * (-0.157 + 0.247 * u), -cos(a + 0.12), sin(a + 0.12)
            )
        if self.sequence and self.sequence[0] == "upright_row":
            if u <= 0.33:
                return upright(s, u / 0.33)
            if u < 0.67:
                t = ramp((u - 0.33) / 0.34)
                a = 2.68 * t
                return upright(s, 1)[0], unit(
                    -s * 0.88 * (1 - t), -0.39 - 0.53 * sin(a), -0.39 + 1.36 * t
                )
            t = ramp((u - 0.67) / 0.33)
            return upright(s, 1)[0].lerp(lockout(s)[0], t), unit(
                -s * 0.11 * t, -0.63 * (1 - t), 0.97
            )
        # A normalized linear blend accelerates abruptly near the middle of
        # this wide shoulder arc. Spherical interpolation keeps roll smooth.
        t = ramp((u - 0.435) / 0.565)
        return unit(s * 0.71, -0.42, -0.46).slerp(lockout(s)[0], t), unit(
            -s * 0.18, -0.09, 1
        )


class SideFlexion(UpperDumbbells):
    def camera(self, scene):
        if self.action == "风车式":
            # Centre the height of the overhead dumbbell as well as the feet.
            frame_camera(scene, (3.65, -4.2, 1.05), (0.01, -0.03, 0.966), 4.17, 67)
        else:
            super().camera(scene)

    def place(self, u):
        self.reach = u
        super().place(u)
        if self.action == "风车式":
            self.p.set_pelvis(
                (0.15 * u, 0.045 + 0.186 * u, 0.869 - 0.058 * u),
                pitch_deg=54 * u,
                roll_deg=-18 * u,
            )
            self.p.set_spine(
                twist_z_deg=37 * u,
                side_y_deg=-21 * u,
                head_yaw_deg=33 + 34 * u,
                head_pitch_deg=-42 - 18 * u,
            )
            self.put_legs(self.ankles)
        else:
            self.p.set_spine(side_y_deg=26 * u)

    def idle(self, side, sign):
        hip = self.p.bone_world_head("upperleg01." + side)
        point = hip + Vector((sign * 0.16, -0.094, 0.16))
        if self.action == "风车式":
            shoulder = self.p.bone_world_head("upperarm01." + side)
            knee = self.p.bone_world_head("lowerleg01." + side)
            aim = knee + Vector((sign * (0.195 - 0.29 * self.reach), -0.146, -0.25))
            point = shoulder + (aim - shoulder).normalized() * 0.544
        self.p.pose_arm_relaxed(side, point, (sign, 0.2, 0))

    def arm_path(self, side, s, u):
        if self.action == "风车式":
            return unit(s * 0.105, -0.04, 1), unit(-s * 0.035, -0.022, 1)
        return unit(s * 0.29, 0.01, -1), unit(s * 0.09, -0.13, -1)


class LoadedWalk(UpperDumbbells):
    """Walk forward relative to a tracking camera with alternating stance feet."""

    balanced = "walk"

    def __init__(self, scene, pose, body, ex):
        super().__init__(scene, pose, body, ex)
        # Drive each ankle from the prescribed stride just as a fixed foot
        # follows a stationary contact, while preserving its solved rotation.
        for side, target in self.foot_anchors.items():
            constraint = pose.pose["foot." + side].constraints.new("COPY_LOCATION")
            constraint.target = target
            constraint.name = "Stride contact"
            constraint.owner_space = constraint.target_space = "WORLD"

    def setup(self):
        self.fixed = dict.fromkeys(self.fixed, False)
        self.overhead = self.params["load_position"] == "overhead"
        super().setup()

    def place(self, u):
        phase = 2 * pi * u
        self.p.set_pelvis(
            (0.024 * sin(phase), 0.025, 0.815 - 0.01 * cos(2 * phase)),
            yaw_deg=2 * cos(phase),
        )
        self.p.set_spine(twist_z_deg=-4 * cos(phase))
        feet = {k: v.copy() for k, v in self.ankles.items()}
        for side, sign in SIDES:
            feet[side].y -= sign * 0.146 * cos(phase)
            feet[side].z += max(0, -sign * sin(phase)) * 0.073
        self.ankle_targets = feet
        self.put_legs(feet)

    def foot_measurements(self, u, side):
        sign = 1 if side == "L" else -1
        return self.foot_anchors[side], max(0, -sign * sin(2 * pi * u)) * 0.073

    def arm_path(self, side, s, u):
        if self.overhead:
            return lockout(s)
        swing = s * 0.11 * cos(2 * pi * u)
        return unit(s * 0.32, swing, -1), unit(s * 0.11, swing - 0.13, -1)

    def camera(self, scene):
        frame_camera(
            scene,
            (4.2, -3.5, 1.10),
            (0, 0, 1.06 if self.overhead else 0.87),
            4.6 if self.overhead else 4,
            65,
        )


class CalfRaise(UpperDumbbells):
    leg_motion = True

    def setup(self):
        if self.params["body_setup"] != "standing":
            raise ValueError("坐姿提踵需要大腿负重或双脚夹铃接触")
        self.unilateral = self.mode == "unilateral"
        if self.unilateral:
            self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")
        self.fixed = dict.fromkeys(self.fixed, False)
        self.posture = "standing"
        self.base_xyz = (0, 0.045, 0.865)
        self.angle = 0
        self.calibrate_feet(lambda: UpperDumbbells.place(self, 0))

    def place(self, u):
        feet = {side: v.copy() for side, v in self.ankles.items()}
        angle = radians(23 * u)
        height = 0.176 * sin(angle) - 0.066 * (1 - cos(angle))
        self.p.set_pelvis(
            (0.068 if self.unilateral else 0, 0.043 - 0.034 * u, 0.865 + height)
        )
        for v in feet.values():
            v.z += height
            v.y -= 0.176 * (1 - cos(angle)) + 0.066 * sin(angle)
        tilts = dict.fromkeys(feet, 23 * u)
        if self.unilateral:
            # Only the stance ankle plantarflexes. Let the free instep
            # stay against the back of the stance ankle during the lift.
            feet["R"] = feet["L"] + Vector((-0.0405, 0.139, 0.084))
            tilts["R"] = 0
        self.put_legs(
            feet, tilts, knee_offsets={"R": -0.24} if self.unilateral else None
        )

    def measure(self, u, p, ids, patches, pen, contact):
        if not self.unilateral:
            return
        free = patches["foot.R"]
        leg = patches["leg.L"]
        contact["ankle brace"] = 1000 * min(
            leg.bvh.find_nearest(v)[3] for v in free.xyz
        )
        pen["free foot / stance leg"] = 1000 * free.overlap(leg)
        pen["free foot / stance foot"] = 1000 * free.overlap(patches["foot.L"])
        pen["crossed legs"] = 1000 * patches["leg.R"].overlap(leg)

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], None if self.unilateral and side == "R" else 0

    def arm_path(self, side, s, u):
        return unit(s * 0.32, 0.01, -1), unit(s * 0.11, -0.12, -1)

    def camera(self, scene):
        frame_camera(scene, (3.9, 3.7, 0.78), (0, 0, 0.88), 4.1, 67)


class SupportedWrist(UpperDumbbells):
    thigh_support = True

    def place(self, u):
        self.close_feet = self.mode == "bilateral" and self.grip == "supinated"
        for side, s in SIDES:
            self.ankles[side].x = s * (0.062 if self.close_feet else 0.232)
        self.p.set_pelvis(self.base_xyz, pitch_deg=43.5 if self.close_feet else 46)
        if self.close_feet:
            for side, s in SIDES:
                self.p.pose_leg(
                    side, self.ankles[side], (s * 0.24, -1, 0.02), (0, -1, 0)
                )
            return
        self.put_legs(self.ankles)

    def arm_path(self, side, s, u):
        return unit(s * 0.055, -0.15, -1), unit(-s * 0.19, -1, -0.12)

    def hand_direction(self, fore, u):
        if self.params["cycle"] == "eccentric":
            u = 1 - u
        theta = radians(-29 + 62 * u)
        return unit(0, -cos(theta), sin(theta))

    def camera(self, scene):
        frame_camera(scene, (1.93, -5.1, 1.63), (0, -0.14, 0.68), 3.55, 70)


def extra_template(motion):
    if motion == "臀推/桥":
        from hip_extension import HipExtension

        return HipExtension
    if motion in ("夹胸/飞鸟", "反向飞鸟", "耸肩", "直立划船", "面拉"):
        return UpperArc
    if motion in ("借力推举", "负重姿势保持", "组合动作"):
        return DynamicPress
    if motion in ("躯干侧屈", "风车式"):
        return SideFlexion
    if motion == "行走/负重行走":
        return LoadedWalk
    if motion == "踝部屈伸":
        return CalfRaise
    if motion == "腕部屈伸":
        return SupportedWrist
    return None
