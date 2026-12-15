"""Elbow extension, shoulder flexion and overhead travel with head clearance."""

from math import pi, sin

from bar_legs import humerus
from bar_motion import BarRig
from bar_press import Support
from batch_templates import ramp, unit
from mathutils import Vector
from qa_check import signed
from rigging import SIDES, lock
from studio import frame_camera
from upper import lean


class Extension(Support):
    def prepare(self):
        self.ez = self.params["equipment"] == "ez_bar"
        self.half = 0.169 if self.ez else 0.209
        self.flat = self.posture == "supine"

    def sample(self, u):
        arm = 163 if self.flat and self.ez else 182 if self.flat else 188
        # Keep the long straight shaft above the forehead with the occiput resting on the pad.
        end = (78 if self.ez else 71) if self.flat else (52 if self.ez else 61)
        return self.symmetric(
            lean(arm), lean((arm - 14) * (1 - u) + end * u), 0.125 if self.ez else 0.149
        )

    def measure(self, u, p, ids, patches, pen, contact):
        if u >= 0.999 and self.flat and not self.ez:
            d = min(
                float(signed(p[ids["head"]], o).min())
                for o in self.bar.children
                if o.name.startswith("Bar shaft")
            )
            contact["forehead / stop"] = 1000 * max(0.022 - d, d - 0.065, 0)

    def camera(self, scene):
        if self.flat:
            frame_camera(scene, (4.41, -2.29, 1.94), (0, 0.113, 0.667), 4.12, 66)
        else:
            frame_camera(scene, (4.66, 2.98, 1.61), (0, 0, 1.016), 4.66, 66)


class Pullover(Support):
    def prepare(self):
        self.ez = self.params["equipment"] == "ez_bar"
        inner = any("内斜段" in line for line in self.ex.steps)
        bent = any("30度" in line for line in self.ex.steps)
        self.elbow = 31 if bent else 22 if inner else 10
        self.half = 0.151 if inner else 0.245 if self.ez else 0.219

    def sample(self, u):
        base = 191 - 97 * u
        objects = self.symmetric(
            lean(base + self.elbow * 0.47),
            lean(base - self.elbow * 0.53),
            0.045
            if self.half < 0.18
            else 0.223
            if self.ez
            else 0.173
            if self.elbow > 15
            else 0.092,
        )
        for side, s in SIDES:
            humerus(self.p, side, s * 28 * u)
        return objects

    def camera(self, scene):
        frame_camera(scene, (5.28, 2.14, 1.72), (0, 0.154, 0.621), 4.46, 64)


class Raise(BarRig):
    def setup(self):
        self.stand(0, 0.862, 0.021)
        self.half = 0.228

    def sample(self, u):
        base = -17 - 77 * u
        return self.symmetric(lean(base + 5), lean(base - 5), 0.162)

    def camera(self, scene):
        frame_camera(scene, (4.41, -3.03, 1.39), (0, -0.21, 0.854), 4.24, 65)


def overhead_path(t, u, behind=False):
    sh = (t.joint("upperarm01") + t.joint("upperarm01", "R")) * 0.5
    if behind:
        offset = Vector(
            (
                0,
                0.083
                + 0.065 * sin(pi * min(1, u * 1.7))
                - 0.101 * ramp((u - 0.49) / 0.51),
                0.054 + u * 0.4765,
            )
        )
    else:
        offset = Vector(
            (
                0,
                -0.154
                - 0.052 * sin(pi * min(1, u * 1.7))
                + 0.13 * ramp((u - 0.50) / 0.5),
                0.094 + u * 0.413,
            )
        )
    t.bar.location = sh + offset
    for side, s in SIDES:
        f = unit(0, -1.48 * (1 - u) if behind else 0.19 * (1 - u), 1)
        pole = unit(s * (1.2 if behind else 1.28), 0.423 if behind else -0.04, -1)
        t.reach(side, t.axis(side), f, pole)
        humerus(t.p, side, (24 if behind else 26) * (1 - u) * s)
    return [t.bar, *t.goals.values()]


class Vertical(Support):
    def setup(self):
        self.seated = self.params["body_setup"] == "seated"
        self.behind = "behind_neck" in self.params.get("modifiers", [])
        if self.behind:
            self.load = "neck_press"
        self.cross = self.params.get("upper_variant") == "bradford"
        if self.seated:
            super().setup()
        else:
            self.stand(0, 0.871, 0.017)
            self.foot_floor = {"L": 0, "R": 0}
            self.foot_anchors = {
                s: lock(self.p, self.pf, "foot." + s) for s, _ in SIDES
            }
        self.half = 0.358 if self.behind else 0.412 if self.cross else 0.36

    def correct_fold(self, body, pose, u, delta):
        if self.behind:
            from bar_legs import ShoulderLoad

            ShoulderLoad.correct_fold(self, body, pose, u, delta)

    def sample(self, u):
        if not self.cross:
            if not self.seated:
                self.p.set_spine(
                    head_pitch_deg=-7 * (1 - u) if not self.behind else 10 * (1 - u)
                )
            return overhead_path(self, u, self.behind)
        sh = (self.joint("upperarm01") + self.joint("upperarm01", "R")) * 0.5
        y = -0.186 + 0.347 * ramp((u - 0.275) / 0.45)
        z = 0.105 + 0.284 * min(ramp(u / 0.403), ramp((1 - u) / 0.403))
        self.bar.location = sh + Vector((0, y, z))
        for side, s in SIDES:
            self.reach(
                side,
                self.axis(side),
                unit(0, 0.14 - 0.58 * u, 1),
                unit(s * 1.35, -0.24 + 0.18 * u, -1 + 0.5 * u),
            )
            humerus(self.p, side, s * 25)
        return [self.bar, *self.goals.values()]

    def measure(self, u, p, ids, patches, pen, contact):
        d = min(
            float(signed(p[ids["head"]], o).min())
            for o in self.bar.children
            if o.name.startswith("Bar shaft")
        )
        if d < 0.02:
            pen["head clearance"] = 1000 * (0.025 - d)
        if u < 0.001 and self.behind:
            contact["bar / traps"] = 1000 * abs(
                min(
                    float(signed(p[ids["trunk"]], o).min())
                    for o in self.bar.children
                    if o.name.startswith("Bar shaft")
                )
            )

    def camera(self, scene):
        frame_camera(
            scene,
            (0.18, 5.27, 1.11) if self.behind else (4.63, -2.48, 1.34),
            (0, -0.035, 0.85 if self.seated else 1.02),
            4.45 if self.seated else 4.66,
            66,
        )
