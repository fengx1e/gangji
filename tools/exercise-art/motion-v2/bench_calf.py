"""Forefoot contact on a step, with a fixed rail, palms or bench."""

from math import cos, pi, radians, sin

import numpy as np
from batch_templates import bent_leg, unit
from freebody import FreeBody, flat_frame, rot, spread_hand
from mathutils import Vector
from pulley_body import PulleyBody
from qa_check import signed
from rigging import SIDES
from studio import frame_camera, update
from variants import patch


def ramp(t, a, b):
    return 0.5 - 0.5 * cos(pi * min(1, max(0, (t - a) / (b - a))))


class Heel(FreeBody):
    def setup(self):
        self.bent = self.params["leg_shape"] == "bent_knee"
        self.donkey = self.params["support"] == "bench_hand"
        self.fixed = dict.fromkeys(self.fixed, False)
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.width = 0.115
        self.step = self.gear.platform(0.103, -0.218, (0.535, 0.155))
        self.fit = []
        self.knots = np.linspace(0, 1, 9)
        self.extra_contacts = {}
        if self.alternating:
            self.balanced = tuple(
                (f - 1) / 44 if f < 46 else -(f - 46) / 44 if f < 90 else 0.0
                for f in range(1, 91)
            )
            self.poses = (1, 14, 30)
            pos = (-0.395, -0.297, 1.19)
            PulleyBody.post_grip(self, "R", pos, (-0.432, -0.317), upright=True)
        else:
            self.open_palm = True
            for side, s in SIDES:
                spread_hand(self.p, side, s)
            if self.donkey:
                self.balanced = tuple(
                    0.5 - 0.5 * cos(pi * max(0, min((f - 1) / 25, 1, (89 - f) / 34)))
                    for f in range(1, 91)
                )
                self.poses = (1, 14, 36)
                self.support = self.gear.platform(0.661, -0.639, (0.776, 0.423))
            else:
                self.support = self.pf.pad(
                    "Wall rest", (0.853, 0.034, 1.781), (0, -0.553, 1.781 / 2)
                )
            self.extra_contacts = {
                "support." + side: ("hand." + side, self.support) for side, s in SIDES
            }
        for h in self.knots:
            self.pose(h, 0, 0)
            self.fit.append(
                0.0007 - float(signed(patch(self, "foot.L"), self.step).min())
            )

    def pose(self, h, shift, free):
        angle = -19 + 46 * h
        delta = (
            np.interp(h, self.knots, self.fit)
            if len(self.fit) == len(self.knots)
            else 0
        )
        rise = 0.158 * sin(radians(angle)) + delta
        base = 0.842 if self.bent else 0.913 if self.donkey else 0.868
        y = 0.01 - 0.051 * h
        self.p.set_pelvis(
            (0.087 * shift, y, base + 0.103 + rise),
            pitch_deg=79 if self.donkey else 6 if self.bent else 0,
        )
        self.p.set_spine(head_pitch_deg=-23 if self.donkey else 0)
        self.ankle_targets = {}
        for side, s in SIDES:
            loose = max(0, -free * s)
            a = Vector(
                (
                    s * (self.width + 0.027 * loose),
                    -0.038 - 0.067 * sin(radians(angle)) + 0.133 * loose,
                    0.103 + 0.071 + rise + 0.104 * loose,
                )
            )
            self.ankle_targets[side] = a
            bent_leg(
                self.p, side, a, unit(s * 0.11, -1, 0), angle + (9 - angle) * loose
            )
        update()

    def place(self, u):
        if self.alternating:
            t = abs(u)
            s = 1 if u > 0 else -1
            self.unloaded = s * (ramp(t, 0.285, 0.409) - ramp(t, 0.878, 1))
            self.pose(
                ramp(t, 0, 0.276) - ramp(t, 0.392, 0.899),
                s * (ramp(t, 0.19, 0.398) - ramp(t, 0.885, 1)),
                self.unloaded,
            )
        else:
            self.unloaded = 0
            self.pose(u, 0, 0)

    def arms(self, u):
        if self.alternating:
            PulleyBody.brace_post(self)
            self.loose("L", 1, "sides")
            return
        for side, s in SIDES:
            if self.donkey:
                flat = flat_frame(s, 5)
                goal = (s * 0.242, -0.536, 0.689)
                pole = unit(s * 0.73, 1, 0.16)
            else:
                flat = rot(-90) @ flat_frame(s, 5)
                goal = (s * 0.236, -0.508, 1.316)
                pole = unit(s * 0.788, 0.211, -1)
            self.palm(
                side, goal, pole, flat @ unit(0, -1, 0), flat @ unit(0, 0, -1), True
            )

    def measure(self, u, p, ids, patches, pen, contact):
        t = abs(u)
        for side, s in SIDES:
            if self.alternating and u * s < 0 and 0.285 < t < 1:
                continue
            foot = p[ids["foot." + side]]
            contact["step." + side] = 1000 * abs(float(signed(foot, self.step).min()))

    def camera(self, scene):
        frame_camera(
            scene,
            (-4.34, 3.159, 1.334) if self.alternating else (5.834, 1.644, 1.084),
            (0, -0.289 if self.donkey else -0.053, 0.664 if self.donkey else 0.875),
            3.632 if self.donkey else 4.36,
            67,
        )
