"""Dynamic pulls, closed-chain rows and floor-to-standing phases."""

from math import cos, radians, sin

import numpy as np
from assemblies import RADIUS, THICKNESS, orient_prop
from batch_templates import UpperDumbbells, bent_leg, pose_matrix, ramp, unit
from hand_grip import _palm_frame_in_wrist_local
from mathutils import Vector
from rigging import SIDES, palm_rotation, solve
from studio import frame_camera
from variants import patch


def choose(ex):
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
                0.855 - (0.316 if self.snatch else 0.19) * t - 0.092 * catch,
            ),
            pitch_deg=(69 if self.snatch else 44) * t,
        )
        self.p.set_spine(head_pitch_deg=-15 * t)
        for s, d in SIDES:
            bent_leg(self.p, s, self.ankles[s], unit(d * 0.54, -1, 0), 0)

    def arm_path(self, side, s, u):
        lift = ramp((u - 0.16) / 0.42)
        press = ramp((u - 0.55) / 0.45)
        a = radians(7 + 168 * ramp((u - 0.15) / 0.52))
        return unit(
            (0.31 if not self.snatch else -0.14)
            + (0.24 if not self.snatch else 0.69) * lift
            - 0.37 * press,
            -0.396 - 0.43 * lift + 0.75 * press,
            -1 + 0.43 * lift + 1.57 * press,
        ), unit(
            (-0.42 if self.snatch else 0.046) * (1 - lift) - 0.10 * lift,
            -sin(a),
            -cos(a),
        )

    def idle(self, side, sign):
        sh = self.p.bone_world_head("upperarm01.R")
        self.p.pose_arm_relaxed("R", sh + Vector((-0.34, 0.036, -0.305)), (-1, 0.12, 0))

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
        frame_camera(scene, (4.85, -2.18, 2.28), (0, 0, 0.396), 3.95, 63)


class Roman(UpperDumbbells):
    def setup(self):
        self.posture = "hinge"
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
            normal = unit(0, -1, 1) if not i else unit(0, -1, -1)
            pts = patch(self, region)
            dist = (pts - np.array(base)) @ np.array(normal)
            top = base + normal * (float(dist.min()) - 0.034)
            block = self.pf.pad(
                name, (0.54, 0.23, 0.068), top, (45 if not i else 135, 0, 0)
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
            "Decline", (0.35, 1.15, 0.066), center, (self.angle + 90, 0, 0)
        )
        for d in (-1, 1):
            z = center.z - 0.112 * d - 0.041
            self.pf.box("Strut", (0.068, 0.078, z), (0, center.y + 0.42 * d, z * 0.5))
        self.pf.cyl(
            "Ankle bolster", 0.058, 0.51, (0, -0.56, 0.71), (0, 90, 0), mat="pad"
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
