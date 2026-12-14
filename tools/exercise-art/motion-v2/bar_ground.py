"""Loaded trunk flexion and a rolling plate, each relative to a fixed support."""

from math import cos, radians, sin, sqrt

import numpy as np
from bar_motion import BarRig
from bar_power import window
from batch_templates import bent_leg, unit
from mathutils import Vector
from rigging import SIDES, lock
from studio import frame_camera, update
from upper import lean
from variants import patch


class SitPress(BarRig):
    balanced = "circuit"
    poses = (1, 27, 48)

    def setup(self):
        self.half = 0.339
        self.radius = 0.114
        self.floor_back = True
        self.heights = []
        for h in np.linspace(0, 1, 9):
            self.place(h)
            self.heights.append(0.124 - float(patch(self, "trunk")[:, 2].min()))
        self.place(0)
        self.anchors = {
            side: lock(self.p, self.pf, "foot." + side) for side, s in SIDES
        }

    def place(self, u):
        z = (
            float(np.interp(u, np.linspace(0, 1, 9), self.heights))
            if len(self.heights) == 9
            else 0.122
        )
        self.p.set_pelvis((0, 0, z), pitch_deg=-90 + 52 * u)
        self.p.set_spine(head_pitch_deg=8 + 4 * u)
        for side, s in SIDES:
            bent_leg(
                self.p,
                side,
                Vector((s * 0.135, -0.492, 0.067)),
                unit(0.08 * s, -0.20, 1),
                0,
            )

    def foot_measurements(self, u, side):
        return self.anchors[side], 0

    def sample(self, u):
        sit = window(u, 0.012, 0.303, 0.756, 0.995)
        arm = window(u, 0.309, 0.528, 0.564, 0.747)
        self.place(sit)
        sh = (self.joint("upperarm01") + self.joint("upperarm01", "R")) * 0.5
        rot = self.rig.matrix_world.to_3x3().normalized()
        low = rot @ Vector((0, -0.267 + 0.04 * sit, -0.158 + 0.073 * sit))
        self.bar.location = sh + low.lerp(Vector((0, -0.086, 0.527)), arm)
        for side, s in SIDES:
            self.reach(
                side,
                self.axis(side),
                unit(0, -0.3 * sit * (1 - arm), 1),
                unit(s * 1.12, -1, -0.33 - 1.23 * sit),
            )
        return [self.bar, *self.goals.values()]

    def camera(self, scene):
        frame_camera(scene, (4.68, 1.91, 1.137), (0, 0.025, 0.51), 3.97, 65)


class Roll(BarRig):
    def setup(self):
        self.half = 0.216
        self.radius = 0.154
        self.pf.box("Knee mat", (0.634, 0.84, 0.016), (0, 0.105, -0.008), mat="pad")
        self.knee_z = 0.061
        self.toe_z = 0.201
        self.heights = []
        for i in range(2):
            self.place(0)
            self.toe_z += 0.002 - float(patch(self, "foot.L")[:, 2].min())
        for u in np.linspace(0, 1, 11):
            self.place(u)
            leg = patch(self, "leg.L")
            self.heights.append(self.knee_z + 0.002 - float(leg[:, 2].min()))
        self.place(0)
        self.anchors = {
            side: lock(self.p, self.pf, "foot." + side) for side, s in SIDES
        }

    def equipment(self):
        super().equipment()
        self.wheels = []
        for o in self.bar.children:
            if o.name.startswith("Bar plate"):
                o.rotation_mode = "QUATERNION"
                s = 1 if o.location.x > 0 else -1
                self.pf.cyl(
                    "Wheel mark",
                    0.018,
                    0.002,
                    (-0.101, 0, s * 0.022),
                    mat="steel",
                    parent=o,
                )
                self.wheels.append((o, o.rotation_quaternion.copy()))

    def foot_measurements(self, u, side):
        return self.anchors[side], 0

    def place(self, u):
        p = self.p
        a = radians(66 * u)
        h = (
            float(np.interp(u, np.linspace(0, 1, 11), self.heights))
            if len(self.heights) == 11
            else self.knee_z
        )
        p.set_pelvis((0, 0, 0.41), pitch_deg=45 + 33 * u)
        p.set_spine(head_pitch_deg=-8)
        rel = self.joint("upperleg01")
        p.rig.location += Vector(
            (0, -p.upper_leg_len * sin(a) - rel.y, h + p.upper_leg_len * cos(a) - rel.z)
        )
        update()
        for side, s in SIDES:
            knee = Vector((s * 0.104, 0, h))
            ankle = Vector(
                (
                    s * 0.104,
                    sqrt(p.lower_leg_len**2 - (self.toe_z - self.knee_z) ** 2),
                    self.toe_z,
                )
            )
            hip = self.joint("upperleg01", side)
            bent_leg(p, side, ankle, (knee - hip).normalized(), 72, 0.038)

    def sample(self, u):
        from math import acos, atan2, degrees

        from mathutils import Matrix

        self.place(u)
        sh = self.joint("upperarm01")
        if not hasattr(self, "span"):
            self.symmetric(lean(4), lean(-4), 0.089)
            d = self.bar.location - sh
            self.span = sqrt(d.y * d.y + d.z * d.z)
            self.ref = degrees(atan2(d.y, -d.z))
        a = (
            degrees(acos(min(1.0, max(-1.0, (sh.z - self.radius) / self.span))))
            + self.ref
        )
        result = self.symmetric(lean(4 - a), lean(-4 - a), 0.089)
        if not hasattr(self, "start"):
            self.start = self.bar.location.y
        roll = (self.start - self.bar.location.y) / self.radius
        for obj, q in self.wheels:
            obj.rotation_quaternion = Matrix.Rotation(roll, 3, "X").to_quaternion() @ q
            result.append(obj)
        return result

    def measure(self, u, p, ids, patches, pen, contact):
        contact["rolling plate"] = abs(self.bar.location.z - self.radius) * 1000
        for side, _ in SIDES:
            contact["knee / floor." + side] = (
                abs(float(p[ids["leg." + side], 2].min())) * 1000
            )
            contact["knee pivot." + side] = abs(self.joint("lowerleg01", side).y) * 1000

    def camera(self, scene):
        frame_camera(scene, (5.4, -2.99, 1.61), (0, -0.646, 0.441), 4.52, 66)
