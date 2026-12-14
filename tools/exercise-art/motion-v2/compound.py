"""Dynamic pulls, closed-chain rows and floor-to-standing phases."""

from math import cos, pi, radians, sin

import numpy as np
from assemblies import RADIUS, THICKNESS, orient_prop
from batch_templates import UpperDumbbells, bent_leg, pose_matrix, ramp, unit
from hand_grip import _palm_frame_in_wrist_local
from mathutils import Vector
from rigging import SIDES, palm_rotation, solve
from studio import frame_camera, update
from variants import patch


def choose(ex):
    if ex.motion == "组合动作" and "jump_in" in ex.params.get("phase_sequence", []):
        return Circuit
    if ex.motion == "土耳其起立":
        return GetUp
    if ex.motion in ("翻铃/高翻", "抓举"):
        return Power
    if ex.motion == "俯撑划船":
        return Plank
    if ex.motion == "背伸":
        return Roman
    if ex.motion == "卷腹":
        return Decline
    return None


class Power(UpperDumbbells):
    def setup(self):
        self.snatch = self.ex.motion == "抓举"
        self.posture = "standing"
        self.poses = (1, 19, 38)
        self.ankles = {s: Vector((d * 0.239, -0.09, 0.069)) for s, d in SIDES}
        self.calibrate_feet(lambda: self.place(0))

    def place(self, u):
        t = (
            1 - ramp(u / 0.52)
            if self.snatch
            else ramp(u / 0.16) - ramp((u - 0.16) / 0.34)
        )
        catch = 0 if self.snatch else ramp((u - 0.41) / 0.15) - ramp((u - 0.56) / 0.16)
        self.p.set_pelvis(
            (
                0,
                0.025 + 0.169 * t,
                0.855 - (0.307 if self.snatch else 0.19) * t - 0.092 * catch,
            ),
            pitch_deg=(69 if self.snatch else 44) * t,
        )
        self.p.set_spine(head_pitch_deg=-15 * t)
        for s, d in SIDES:
            bent_leg(self.p, s, self.ankles[s], unit(d * 0.54, -1, 0), 0)

    def arm_path(self, side, s, u):
        lift = ramp((u - 0.16) / 0.42)
        press = ramp((u - 0.509) / 0.491)
        a = radians(7 + 168 * ramp((u - 0.139) / 0.548))
        return unit(
            (0.67 if not self.snatch else -0.14)
            + (-0.12 if not self.snatch else 0.69) * lift
            - 0.37 * press,
            (-0.054 if self.snatch else -0.10) - 0.51 * lift + 0.47 * press,
            -1 + 0.43 * lift + 1.57 * press,
        ), unit(
            (-0.42 if self.snatch else 0.19) * (1 - lift) - 0.10 * lift,
            -sin(a),
            -cos(a),
        )

    def idle(self, side, sign):
        sh = self.p.bone_world_head("upperarm01.R")
        self.p.pose_arm_relaxed("R", sh + Vector((-0.385, 0.04, -0.166)), (-1, 0.12, 0))

    def camera(self, scene):
        frame_camera(scene, (2.65, -4.93, 1.35), (0, 0, 0.997), 4.57, 64)


class Plank(UpperDumbbells):
    def setup(self):
        self.posture = "plank"
        self.ankles = {s: Vector((d * 0.263, 0.786, 0.156)) for s, d in SIDES}
        self.place(0)
        for s, _ in SIDES:
            self.ankles[s].z += 0.001 - float(patch(self, "foot." + s)[:, 2].min())

    def place(self, u):
        self.p.set_pelvis((0, 0.026, 0.452), pitch_deg=62)
        self.p.set_spine(head_pitch_deg=-10)
        for s, d in SIDES:
            bent_leg(self.p, s, self.ankles[s], unit(0.08 * d, 0.02, -1), 41)

    def arm_path(self, side, s, u):
        return None, None

    def put_hand(self, side, s, arm, fore, u):
        axis = Vector((0, 1, 0))
        down = unit(0, -0.17 + 0.33 * u, -1)
        rot = palm_rotation(self.p.rig, side, axis, down, s)
        _, v, w, c = _palm_frame_in_wrist_local(self.p.rig, side)
        center = Vector((s * (0.25 + 0.06 * u), -0.421 + 0.285 * u, 0.049 + 0.31 * u))
        wrist = center - rot @ (c + v * 0.004 + w * (RADIUS + THICKNESS))
        item = self.gear.grips[side]
        orient_prop(item.carrier, center, axis, down)
        solve(self.p, side, wrist, rot, Vector((s * 0.43, 1, 0.31)))
        goal = self.goals[side]
        goal.location = wrist - center
        goal.rotation_mode = "QUATERNION"
        goal.rotation_quaternion = rot.to_quaternion()
        return item.carrier, goal

    def camera(self, scene):
        frame_camera(scene, (0.98, -4.93, 3.21), (0, 0, 0.396), 3.95, 63)


class Roman(UpperDumbbells):
    def setup(self):
        self.posture = "hinge"
        self.poses = (1, 38, 83)
        self.ankles = {s: Vector((d * 0.134, 0.575, 0.257)) for s, d in SIDES}
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.place(0)
        self.extra_contacts = {}
        for i, (name, region, base) in enumerate(
            [
                ("Hip rest", "leg.L", Vector((0, 0.12, 0.69))),
                ("Foot rest", "foot.L", Vector((0, 0.55, 0.19))),
            ]
        ):
            normal = unit(0, 1, 1) if not i else unit(0, -1, -1)
            pts = patch(self, region)
            dist = (pts - np.array(base)) @ np.array(normal)
            top = base + normal * (float(dist.min()) - (0.034 if i else 0.03748))
            block = self.pf.pad(
                name, (0.54, 0.23, 0.068), top, (-45 if not i else 135, 0, 0)
            )
            self.extra_contacts[name] = (region, block)
            self.pf.box(
                "Post", (0.073, 0.078, top.z - 0.046), (0, top.y, (top.z - 0.046) / 2)
            )
        self.pf.box("Base", (0.54, 0.694, 0.039), (0, 0.366, 0.0195))

    def place(self, u):
        self.p.set_pelvis((0, 0, 0.867), pitch_deg=45 + 58 * u)
        self.p.set_spine(head_pitch_deg=-7)
        for s, d in SIDES:
            bent_leg(self.p, s, self.ankles[s], unit(d * 0.14, -1, -1), 45)

    def arm_path(self, side, s, u):
        return unit(s * 0.33, -0.18, -1), unit(s * 0.108, -0.28, -1)

    def camera(self, scene):
        frame_camera(scene, (5.15, -1.34, 1.52), (0, 0, 0.68), 3.76, 64)


class Decline(UpperDumbbells):
    common_load = True

    def setup(self):
        self.posture = "supine"
        self.angle = -90 + self.params.get("bench_angle_deg", -15)
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.place(0)
        n = pose_matrix(self.angle) @ Vector((0, -1, 0))
        center = Vector((0, 0.046, 0.61))
        pts = patch(self, "trunk")
        depth = float(((pts - np.array(center)) @ np.array(n)).min())
        center += n * (depth - 0.033)
        self.chest_pad = self.pf.pad(
            "Decline",
            (0.35, 0.87, 0.066),
            center + pose_matrix(self.angle + 90) @ Vector((0, 0.13, 0)),
            (self.angle + 90, 0, 0),
        )
        for d in (-1, 1):
            z = center.z - 0.112 * d - 0.041
            self.pf.box("Strut", (0.068, 0.078, z), (0, center.y + 0.42 * d, z * 0.5))
        for s in [-1, 1]:
            self.pf.box(
                "Bolster riser", (0.034, 0.042, 0.738), (s * 0.231, -0.59, 0.369)
            )
            self.pf.box(
                "Bolster base", (0.039, 0.465, 0.041), (s * 0.231, -0.42, 0.021)
            )
        self.pf.box("Cross beam", (0.49, 0.088, 0.044), (0, -0.252, 0.022))
        self.pf.box("Bench rail", (0.085, 0.74, 0.08), (0, 0.012, 0.524), (-15, 0, 0))
        self.pf.cyl(
            "Ankle bolster", 0.058, 0.51, (0, -0.59, 0.738), (0, 90, 0), mat="pad"
        )

    def place(self, u):
        self.p.set_pelvis((0, 0, 0.61), pitch_deg=self.angle)
        self.p.set_spine(flex_x_deg=39 * u, head_pitch_deg=11 + 5 * u)
        for s, d in SIDES:
            bent_leg(
                self.p,
                s,
                Vector((d * 0.124, -0.598, 0.61)),
                unit(0.09 * d, -0.12, 1),
                -36,
            )

    def shared_path(self, sh, u):
        self.bell.rotation_mode = "QUATERNION"
        self.bell.rotation_quaternion = pose_matrix(-92 + 38 * u).to_quaternion()
        self.bell.location = sh + pose_matrix(39 * u) @ Vector((0, 0.283, -0.158))

    def cup_pole(self, s):
        return s, 0, 0.79

    def camera(self, scene):
        frame_camera(scene, (5.41, -1.47, 1.43), (0, 0, 0.55), 3.79, 67)


def pulse(t, a, b, c):
    return ramp((t - a) / (b - a)) - ramp((t - b) / (c - b))


class Circuit(Plank):
    balanced = "circuit"

    def setup(self):
        self.rows = "plank_row_left" in self.params["phase_sequence"]
        self.fixed = dict.fromkeys(self.fixed, False)
        self.posture = "plank"
        self.poses = (6, 25, 65) if self.rows else (1, 23, 64)
        self.ankles = {s: Vector((d * 0.239, 0.755, 0.158)) for s, d in SIDES}
        self.place(0 if self.rows else 16 / 89)
        for s, _ in SIDES:
            self.ankles[s].z += 0.001 - float(patch(self, "foot." + s)[:, 2].min())

    def step_fraction(self, u):
        t = 89 * u
        start = 1 if self.rows else ramp(t / 12)
        jump = ramp((t - (26 if self.rows else 28)) / (8 if self.rows else 10))
        return 1 - start + jump - (ramp((t - 82) / 7) if self.rows else 0)

    def place(self, u):
        t = 89 * u
        self.planted = self.step_fraction(u)
        press = pulse(t, 0, 5, 10) if self.rows else pulse(t, 12, 21, 28)
        self.rows_at = (
            {"L": pulse(t, 7, 14, 21) * 0.81, "R": pulse(t, 18, 24, 30) * 0.76}
            if self.rows
            else dict.fromkeys(self.ankles, 0)
        )
        self.clean = max(0, min(1, (t - 34) / 13, (82 - t) / 13))
        self.press = (
            min(1, max(0, (t - 54) / 10)) if t < 64 else max(0, 1 - (t - 64) / 9)
        )
        self.lift = ramp(self.clean) if self.rows else pulse(t, 38, 63, 89)
        self.squat = pulse(t, 47, 51, 55) if self.rows else 0
        self.p.set_pelvis(
            (
                0,
                0.026 + 0.042 * self.planted - 0.028 * self.lift,
                0.452
                + 0.084 * self.planted
                - 0.061 * press
                + 0.288 * self.lift
                - 0.24 * self.squat,
            ),
            pitch_deg=62 - 9 * self.planted + 12 * press - 53 * self.lift,
        )
        self.p.set_spine(
            head_pitch_deg=-11 * (1 - self.lift),
            flex_x_deg=23 * (self.planted - self.lift),
        )
        update()
        self.ankle_targets = {}
        for s, d in SIDES:
            a = self.ankles[s].lerp(Vector((d * 0.204, -0.098, 0.069)), self.planted)
            a.z += 0.049 * sin(pi * self.planted)
            pole = unit(
                d * (0.08 + 0.07 * self.planted),
                -0.02 - 0.98 * self.planted,
                -1 + self.planted,
            )
            self.ankle_targets[s] = a.copy()
            bent_leg(self.p, s, a, pole, 41 * (1 - self.planted))

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], None if 0.001 < self.step_fraction(
            u
        ) < 0.999 else 0

    def put_hand(self, side, s, arm, fore, u):
        load = self.lift
        if load < 0.00001:
            return super().put_hand(side, s, arm, fore, self.rows_at[side])
        a = radians(-8 + 170 * load)
        arm = unit(s * (0.213 + 0.39 * sin(a)), -sin(a), -cos(a))
        b = radians(18 + 156 * load)
        fore = unit(0.038 * s, -sin(b), -cos(b))
        if self.rows:
            a = radians(-8 + 49 * self.clean + 118 * self.press)
            b = radians(12 + 140 * self.clean**1.16 + 23 * self.press)
            arm = unit(s * (0.215 + 0.22 * self.clean), -sin(a), -cos(a))
            fore = unit(s * (0.023 - 0.109 * self.clean), -sin(b), -cos(b))
        return UpperDumbbells.put_hand(self, side, s, arm, fore, u)

    def camera(self, scene):
        frame_camera(scene, (4.6, -3, 1.54), (0, 0.045, 0.99), 4.71, 65)


class GetUp(UpperDumbbells):
    def setup(self):
        self.posture = "supine"
        self.fixed["R"] = False
        self.ankles = {
            "L": Vector((0.182, -0.398, 0.074)),
            "R": Vector((-0.178, -0.773, 0.089)),
        }
        self.poses = (1, 19, 38)
        self.pf.pad("Mat", (1.79, 2.11, 0.018), (0, 0, -0.009))
        self.hand = self.pf.empty("Floor hand")
        self.hand.rotation_mode = "QUATERNION"
        self.goals["R"] = self.hand
        self.place(0)
        self.raise_by = 0.005 - float(patch(self, "trunk")[:, 2].min())

    def place(self, u):
        prop = ramp(u / 0.28)
        bridge = ramp((u - 0.26) / 0.24)
        sweep = ramp((u - 0.39) / 0.28)
        kneel = ramp((u - 0.51) / 0.22)
        stand = ramp((u - 0.73) / 0.27)
        self.prop = prop
        self.push = bridge
        self.free = ramp((u - 0.487) / 0.28)
        bring = ramp((u - 0.84) / 0.16)
        self.p.set_pelvis(
            (
                -0.087 * prop + 0.088 * kneel,
                0.008 - 0.302 * stand - 0.069 * bring,
                0.126
                + getattr(self, "raise_by", 0)
                + 0.045 * prop
                + 0.222 * bridge
                + 0.158 * kneel
                + 0.398 * stand
                + 0.081 * pulse(u, 0.474, 0.585, 0.695),
            ),
            pitch_deg=-90 + 60 * prop + 30 * kneel,
            roll_deg=-21 * (prop - kneel),
        )
        self.p.set_spine(
            head_pitch_deg=12 * (1 - prop),
            twist_z_deg=-16 * (prop - kneel),
            side_y_deg=-15 * bridge * (1 - kneel),
        )
        bent_leg(self.p, "L", self.ankles["L"], unit(0.12, -prop, 1 - prop), 0)
        a = self.ankles["R"].lerp(Vector((-0.159, 0.39, 0.17)), sweep)
        a.x -= 0.148 * sin(pi * sweep)
        a.y -= 0.77 * bring
        a.z += (
            -0.027 * sin(pi * sweep)
            + 0.043 * prop * (1 - sweep)
            + 0.128 * sin(pi * bring)
            - 0.101 * bring
        )
        bent_leg(
            self.p,
            "R",
            a,
            unit(
                -0.032,
                a.z - self.p.bone_world_head("upperleg01.R").z,
                self.p.bone_world_head("upperleg01.R").y - a.y,
            ),
            -56 * (1 - prop) + 35 * (sweep - bring),
        )

    def idle(self, side, sign):
        sh = self.p.bone_world_head("upperarm01.R")
        point = Vector((-0.625, 0.275, 0.041))
        r = palm_rotation(
            self.p.rig,
            "R",
            unit(-1, 0, 0),
            unit(0, -cos(self.free * 1.23), -sin(self.free * 1.23)),
            -1,
        )
        self.hand.location = point.lerp(
            sh + Vector((-0.178, -0.085, -0.397)), self.free
        )
        self.hand.rotation_quaternion = r.to_quaternion()
        solve(self.p, side, self.hand.location, r, Vector((-0.45, 0.8, -0.39)))

    def sample(self, u):
        return [*super().sample(u), self.hand]

    def supporting(self, u):
        return u <= 0.5

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], 0 if side == "L" else None

    def arm_path(self, side, s, u):
        return unit(s * 0.14, -0.068, 1), unit(-0.032 * s, 0, 1)

    def camera(self, scene):
        frame_camera(scene, (-4.53, -3.18, 1.34), (0, -0.017, 0.98), 4.56, 64)
