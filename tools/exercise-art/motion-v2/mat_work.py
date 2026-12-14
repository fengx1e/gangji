"""Prone scapular control and ankle pivots."""

from math import cos, radians, sin

from bar_power import window
from batch_templates import bent_leg, unit
from free_squats import rise
from freebody import FreeBody
from mathutils import Vector
from rigging import SIDES
from studio import frame_camera
from variants import patch


class Scapula(FreeBody):
    balanced = "circuit"
    poses = (1, 19, 63)

    def setup(self):
        self.h = 0.145
        self.ankles = {side: Vector((s * 0.083, 0.792, 0.079)) for side, s in SIDES}
        self.sample(0)
        self.h += 0.001 - float(patch(self, "trunk")[:, 2].min())
        for side, s in SIDES:
            self.ankles[side].z -= float(patch(self, "foot." + side)[:, 2].min())
        self.ground_contacts = ["trunk"]

    def phase(self, t):
        return window(t, 0, 0.179, 0.234, 0.378) + window(
            t, 0.549, 0.704, 0.769, 0.902
        ), window(t, 0.376, 0.556, 0.9, 1)

    def place(self, u):
        lift, angle = self.phase(u)
        self.p.set_pelvis((0, -0.017, self.h), pitch_deg=89)
        self.p.set_spine(flex_x_deg=0, head_pitch_deg=-15)
        for side, s in SIDES:
            self.p.set_clavicle(
                side, lift_deg=16 - 12 * angle - 3 * lift, forward_deg=-18 * lift
            )
            bent_leg(
                self.p, side, self.ankles[side], unit(s * 0.085, 0, -1), 147, 0.087
            )

    def arms(self, u):
        lift, t = self.phase(u)
        angle = radians(37 + 53 * t)
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            dz = 0.069 + 0.146 * lift - sh.z
            ray = unit(s * sin(angle), -cos(angle), 0)
            wrist = sh + ray * (0.48**2 - dz * dz) ** 0.5 + Vector((0, 0, dz))
            self.p.pose_arm_relaxed(
                side,
                wrist,
                unit(0.46 * s, 0.48, 0.98),
                unit(-s * cos(angle), -sin(angle), 0),
            )

    def camera(self, scene):
        frame_camera(scene, (2.44, 2.6, 5.5), (0, -0.11, 0.158), 4.29, 67)


class Pivots(FreeBody):
    def setup(self):
        self.wall = self.params["foot_pivot"] == "heel"
        self.drop = "single_leg_descent" in self.params["modifiers"]
        self.posture = "sides" if self.wall else "hips"
        self.fixed = dict.fromkeys(self.fixed, False)
        if self.wall:
            self.place(0)
            self.arms(0)
            y = max(
                float(patch(self, k)[:, 1].max()) for k in ("trunk", "head", "leg.L")
            )
            self.board = self.pf.box(
                "Wall", (0.805, 0.048, 1.712), (0, y + 0.025, 0.856)
            )
            self.extra_contacts = {"back / panel": ("trunk", self.board)}
        if self.drop:
            self.balanced = "circuit"
            self.poses = (1, 21, 56)

    def phases(self, u):
        if self.drop:
            return 31 * window(u, 0, 0.223, 0.285, 0.393), window(
                u, 0.286, 0.432, 0.808, 0.984
            )
        return (-23 if self.wall else 35) * u, 0

    def place(self, u):
        angle, dip = self.phases(u)
        t = radians(angle)
        lift = -0.027 * sin(t) - 0.055 * (1 - cos(t)) if self.wall else rise(angle)
        dy = -0.071 * sin(t)
        y = 0.037 if self.wall else 0.027 + dy + 0.157 * dip
        z = 0.862 + lift - 0.224 * dip
        if self.wall:
            dy = 0.027 * (1 - cos(t)) - 0.066 * sin(t)
            span = 0.9956 * (self.p.upper_leg_len + self.p.lower_leg_len)
            z = 0.0634 + lift + (span**2 - (0.2996 - dy) ** 2 - 0.0158**2) ** 0.5
        self.p.set_pelvis((0.067 * dip, y, z), pitch_deg=14 * dip)
        self.ankle_targets = {}
        for side, s in SIDES:
            a = Vector(
                (s * 0.119, (-0.312 if self.wall else -0.041) + dy, 0.067 + lift)
            )
            if side == "R" and self.drop:
                a += Vector((0, 0.212, 0.22)) * dip
            self.ankle_targets[side] = a
            bent_leg(
                self.p,
                side,
                a,
                unit(s * 0.118, -1, 0),
                angle + (21 * dip if side == "R" else 0),
                0.046,
            )

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], None if side == "R" and self.phases(u)[
            1
        ] > 0.001 else 0.0

    def camera(self, scene):
        frame_camera(
            scene,
            (5.16, 2.71, 0.24) if not self.wall else (5.77, -1.36, 0.52),
            (0, -0.124 if self.wall else 0, 0.89),
            4.03 if not self.wall else 4.09,
            67,
        )
