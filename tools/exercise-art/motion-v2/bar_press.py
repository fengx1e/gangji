"""Bench, ground and seated bar paths in the user's support plane."""

from math import sqrt

import numpy as np
from assemblies import RADIUS
from bar_motion import BarRig, Z
from batch_templates import UpperDumbbells, unit
from mathutils import Vector
from rigging import SIDES, lock, palm_rotation
from studio import frame_camera, update
from variants import patch


class Support(BarRig, UpperDumbbells):
    def setup(self):
        self.mode = self.params["limb_mode"]
        self.foot_floor = {s: 0.0 for s, _ in SIDES}
        self.ankles = {
            side: Vector((s * self.width, -0.034, 0.067)) for side, s in SIDES
        }
        UpperDumbbells.setup(self)
        self.path = self.__dict__.pop("axis")
        self.__dict__.pop("position")
        self.place(0)
        self.foot_anchors = {
            side: lock(self.p, self.pf, "foot." + side) for side, s in SIDES
        }
        self.prepare()

    def prepare(self):
        pass

    def camera(self, scene):
        UpperDumbbells.camera(self, scene)


class Bench(Support):
    def __init__(self, *args):
        super().__init__(*args)
        self.calibrate()

    def prepare(self):
        self.incline = self.angle + 90
        self.spoto = "pause_above_chest" in self.params.get("modifiers", [])
        self.jm = self.variant == "jm"
        self.ez = self.params["equipment"] == "ez_bar"
        self.wide = any("明显宽于肩" in line for line in self.ex.steps)
        self.half = (
            0.211
            if self.jm
            else 0.389
            if self.wide
            else {"narrow": 0.156, "shoulder": 0.227, "wide": 0.297}[
                self.params["grip_width"]
            ]
        )
        if self.chest_pad and self.incline == 0:
            self.chest_pad.scale.x *= 0.771
        if self.grip == "supinated":
            self.half = 0.306
        self.sh = self.joint("upperarm01")
        self.start_y = self.sh.y - (0.126 if self.incline < 0 else 0.041)
        self.end_y = self.sh.y + (
            0.013
            if self.jm
            else -0.111
            if self.incline == 60
            else (-0.154 if self.half <= 0.23 else -0.131)
            if self.incline > 0
            else -0.14
            if self.incline < 0
            else -0.102
            if self.wide
            else -0.243
            if self.grip == "supinated"
            else -0.173
        )
        if self.params["cycle"] == "paused":
            self.balanced = "bench_pause"
            self.poses = (1, 20, 39)

    def calibrate(self):
        # Solve the upper stop at 99 percent reach; do not drive through a locked elbow.
        palm = palm_rotation(self.rig, "L", self.axis("L"), Z, 1) @ self.offsets["L"]
        self.start_z = (
            self.sh.z
            + palm.z
            + sqrt(
                ((self.p.upper_arm_len + self.p.lower_arm_len) * 0.991) ** 2
                - (self.half - palm.x - self.sh.x) ** 2
                - (self.start_y - palm.y - self.sh.y) ** 2
            )
        )
        if self.jm:
            self.end_z = self.sh.z + 0.203
            return
        if self.floor_back:
            self.end_z = self.sh.z + 0.249
            for _ in range(3):
                self.position(1)
                update()
                self.end_z += (
                    0.0022 - float(patch(self, "upper.L")[:, 2].min())
                ) * 0.87
            return
        self.end_z = self.sh.z + 0.158
        for _ in range(2):
            self.position(1)
            update()
            pts = patch(self, "trunk")
            dy = abs(pts[:, 1] - self.end_y)
            good = dy < RADIUS
            if not good.any():
                raise ValueError("Bar path missed the ribcage")
            z = float((pts[good, 2] + np.sqrt(RADIUS**2 - dy[good] ** 2)).max())
            self.end_z = z + (0.046 if self.spoto else 0.002)

    def position(self, u):
        y = self.start_y + (self.end_y - self.start_y) * u
        z = self.start_z + (self.end_z - self.start_z) * u
        self.bar.location = (0, y, z)
        for side, s in SIDES:
            f = unit(
                0,
                0.95 * u if self.jm else -0.24 if self.grip == "supinated" else 0.03,
                1,
            )
            pole = unit(
                (
                    0.43
                    if self.jm or self.grip == "supinated"
                    else 0.46
                    if self.half <= 0.23
                    else 1.2
                    if self.wide
                    else 0.93
                )
                * s,
                -1,
                -0.16,
            )
            if self.incline == 60:
                pole = unit(s * 1.58, -0.68, -0.48 - 1.9 * u)
            if (
                self.incline == 0
                and not self.floor_back
                and not (self.wide or self.jm)
                and self.half > 0.23
                and self.grip != "supinated"
            ):
                pole = unit(
                    s * (0.71 if self.half > 0.23 else 0.28), -1, -0.19 - 2.12 * u * u
                )
            if self.incline == 30 and self.half > 0.23:
                pole = unit(
                    s * (0.835 if self.half > 0.23 else 0.37), -1, -0.18 - 1.75 * u * u
                )
            if self.grip == "supinated":
                pole = unit(0.39 * s, -1, -0.79)
            self.reach(side, self.axis(side), f, pole)
            if self.incline > 0 or self.grip == "supinated":
                from bar_legs import humerus

                humerus(self.p, side, 22 * s * u)
                if self.grip == "supinated":
                    humerus(self.p, side, 34 * s * u, fore=True)
        return [self.bar, *self.goals.values()]

    def sample(self, u):
        return self.position(u)

    def measure(self, u, p, ids, patches, pen, contact):
        if u < 0.999 or self.jm:
            return
        if self.floor_back:
            for side, _ in SIDES:
                contact["upper arm / floor." + side] = 1000 * abs(
                    float(p[ids["upper." + side], 2].min())
                )
        else:
            from qa_check import signed

            distance = min(
                float(signed(p[ids["trunk"]], o).min())
                for o in self.bar.children
                if o.name.startswith("Bar shaft")
            )
            contact["chest / bar stop"] = (
                abs(distance - (0.04 if self.spoto else 0)) * 1000
            )

    def camera(self, scene):
        if self.spoto:
            return frame_camera(
                scene, (2.81, -5.06, -0.13), (0, 0.034, 0.634), 4.08, 66
            )
        frame_camera(
            scene,
            (3.92, -3.1, 2.62),
            (
                0,
                0.125,
                0.43
                if self.floor_back
                else 0.97
                if self.incline == 60
                else 0.84
                if self.incline > 0
                else 0.678,
            ),
            4.1,
            65,
        )
