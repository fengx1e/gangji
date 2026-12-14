"""Rack drives. All phases depend on one clock, including each split step."""

from math import pi, sin

from bar_legs import ShoulderLoad, humerus
from batch_templates import bent_leg, ramp, unit
from mathutils import Vector
from qa_check import signed
from rigging import SIDES
from studio import frame_camera


def ease(t, a, b):
    return ramp((t - a) / (b - a))


def window(t, a, b, c, d):
    return ease(t, a, b) - ease(t, c, d)


def shoulder_press(t, u):
    if u < 1e-8:
        return t.rack(0)
    u = u * (0.55 + 0.45 * ease(u, 0.33, 0.88))
    basis = t.rig.matrix_world.to_3x3().normalized()
    sh = (t.joint("upperarm01") + t.joint("upperarm01", "R")) * 0.5
    dy = -0.082 - 0.134 * ease(u, 0, 0.212) + 0.199 * ease(u, 0.54, 0.99)
    t.bar.location = sh + basis @ Vector(
        (0, dy, 0.078 + 0.428 * u * min(1.0, u / 0.214) + 0.0093 * ease(u, 0.71, 1))
    )
    for side, s in SIDES:
        w = ease(u, 0, 0.51)
        finger = unit(0, -1 + w, 0.228 + 0.772 * w)
        pole = unit(s * (1.77 - 0.73 * w), -1 + 0.88 * w, 0.32 - 1.32 * w)
        t.reach(side, t.axis(side), basis @ finger, basis @ pole)
        humerus(t.p, side, 43 * s * (1 - w))
    return [t.bar, *t.goals.values()]


class Drive(ShoulderLoad):
    balanced = "circuit"
    correction_times = (
        0.18,
        0.236,
        0.267,
        0.327,
        0.37,
        0.449,
        0.52,
        0.65,
        0.706,
        0.775,
        0.825,
        0.87,
        0.914,
        0.96,
    )

    def leg_setup(self):
        self.load = "front_rack"
        self.half = 0.399
        self.phase = self.params.get("phase_variant")
        self.thruster = self.phase == "thruster"
        self.split = self.phase == "split_jerk"
        self.jerk = self.phase == "jerk"
        if self.split:
            self.fixed = dict.fromkeys(self.fixed, False)
            self.direction = "backward"
        self.poses = (
            1,
            27 if self.thruster else 17,
            58 if self.thruster else 46 if self.jerk or self.split else 51,
        )

    def correct_fold(self, body, pose, u, delta):
        if self.jerk or self.split:
            start = delta.copy()
            super().correct_fold(body, pose, u, delta)
            delta += (delta - start) * 0.31
        else:
            super().correct_fold(body, pose, u, delta)

    def strides(self, u, side):
        if not self.split:
            return 0, 0
        arrive = ease(u, 0.292, 0.443)
        if side == "L":
            close = ease(u, 0.508, 0.574) * 0.56 + ease(u, 0.641, 0.718) * 0.44
        else:
            close = ease(u, 0.58, 0.646)
        return (-0.35 if side == "L" else 0.393) * (arrive - close), 0.056 * (
            sin(pi * arrive) + abs(sin(pi * close * (2 if side == "L" else 1)))
        )

    def place(self, u):
        if self.thruster:
            dip = window(u, 0.01, 0.29, 0.29, 0.472)
            z, y, pitch = 0.866 - 0.372 * dip, 0.033 + 0.173 * dip, 14 * dip
            self.push = window(u, 0.314, 0.636, 0.65, 0.982)
        else:
            dip = window(u, 0, 0.17, 0.17, 0.314)
            drop = (
                window(u, 0.31, 0.449, 0.517, 0.682) if self.jerk or self.split else 0
            )
            z = 0.874 - 0.092 * dip - (0.169 if self.split else 0.184) * drop
            y = 0.023 + 0.033 * dip + (0.013 if self.split else 0.076) * drop
            pitch = 0
            self.push = window(
                u,
                0.166,
                0.495 if self.jerk or self.split else 0.537,
                0.633 if self.jerk or self.split else 0.604,
                0.962,
            )
        self.p.set_pelvis((0, y, z), pitch_deg=pitch)
        self.p.set_spine(head_pitch_deg=-6 - 9 * window(self.push, 0, 0.15, 0.50, 0.95))
        self.ankle_targets = {}
        for side, s in SIDES:
            dy, dz = self.strides(u, side)
            a = self.ankles[side] + Vector((0, dy, dz))
            self.ankle_targets[side] = a
            bent_leg(
                self.p,
                side,
                a,
                unit(s * (0.32 if self.thruster else 0.15), -1, 0),
                0,
                0.22 if self.thruster else 0.12,
            )

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], self.strides(u, side)[1]

    def sample(self, u):
        self.place(u)
        result = shoulder_press(self, self.push)
        if self.split:
            for side, anchor in self.foot_anchors.items():
                anchor.location = self.ankle_targets[side]
                result.append(anchor)
        return result

    def measure(self, u, p, ids, patches, pen, contact):
        d = min(
            float(signed(p[ids["head"]], o).min())
            for o in self.bar.children
            if o.name.startswith("Bar shaft")
        )
        if d < 0.015:
            pen["face clearance"] = 1000 * (0.020 - d)
        if u == 0:
            super().measure(u, p, ids, patches, pen, contact)

    def camera(self, scene):
        frame_camera(scene, (4.75, -2.18, 1.47), (0, -0.007, 1.012), 4.71, 65)
