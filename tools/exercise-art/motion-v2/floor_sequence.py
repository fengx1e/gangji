"""Squat thrust and vertical finish. The two flights have independent arcs."""

from math import pi, sin, sqrt

from bar_power import window
from batch_templates import bent_leg, ramp, unit
from free_jumps import arc, pivot
from free_squats import rise
from freebody import flat_frame, rot, spread_hand
from mathutils import Vector
from push_floor import Press
from rigging import SIDES
from studio import frame_camera, update


class Thrust(Press):
    balanced = "circuit"
    poses = (1, 34, 75)

    def setup(self):
        self.finish = "no_jump" not in self.params["modifiers"]
        self.kneel = self.single = self.spider = self.archer = self.tap = False
        self.width = 0.214
        self.high = 0.0274
        self.outward = 2
        self.sep = 0.083
        self.skin_patches = ("leg.L", "leg.R")
        if not self.finish:
            self.poses = (1, 32, 49)
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        self.fixed = dict.fromkeys(self.fixed, False)
        self.y = -0.354
        self.measure_span()
        self.correction_times = tuple(i / 40 for i in range(1, 40))

    def phases(self, u):
        return 0, 0, 0

    def sequence(self, u):
        t = u if self.finish else u * 0.719
        low = window(t, 0, 0.173, 0.557, 0.719)
        transfer = window(t, 0.19, 0.333, 0.393, 0.541)
        flight = arc(t, 0.19, 0.333) + arc(t, 0.393, 0.541)
        rise_up = arc(t, 0.712, 0.87) if self.finish else 0
        soften = window(t, 0.87, 0.932, 0.934, 1)
        overhead = window(t, 0.647, 0.79, 0.838, 0.997) if self.finish else 0.0
        return low, transfer, flight, rise_up, soften, overhead

    def place(self, u):
        low, k, flight, up, dip, _ = self.sequence(u)
        bend = low * (1 - k)
        wide = window(u, 0.393, 0.541, 0.712, 0.87) if self.finish else 0
        p = 69 * low + 12 * dip + 14 * flight - 43 * bend
        angle = 41 * k + 23 * up
        ankle = 0.067 + rise(angle) + 0.089 * flight + 0.158 * up
        self.p.set_pelvis(
            (
                0,
                0.017 - 0.038 * wide,
                0.864
                - 0.026 * wide * (1 - low)
                - 0.512 * low
                - 0.106 * dip
                + rise(angle) * up
                + 0.158 * up,
            ),
            pitch_deg=p,
        )
        self.p.set_spine(flex_x_deg=60 * bend + 16 * flight, head_pitch_deg=-13 * low)
        sh = (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        anchor = Vector((0, self.y, 0.507))
        self.rig.location += (anchor - sh) * low**3
        update()
        self.ankle_targets = {}
        x = 0.221 + 0.075 * wide
        travel = self.y + sqrt(self.span**2 - (0.507 - 0.163) ** 2)
        for side, s in SIDES:
            a = Vector(
                (
                    s * (x + (self.sep - x) * k),
                    -0.05 - 0.038 * wide + (0.05 + travel) * k + pivot(angle) * up,
                    ankle,
                )
            )
            self.ankle_targets[side] = a
            pole = unit(
                s * (0.085 + 1.368 * low * (1 - k) ** 2),
                -1 + k,
                -k - 0.095 * low - 0.134 * flight,
            )
            bent_leg(self.p, side, a, pole, angle, 0.177 - 0.132 * k)

    def foot_measurements(self, u, side):
        _, _, h, up, _, _ = self.sequence(u)
        return self.foot_anchors[side], None if h + up > 1e-5 else 0.0

    def arms(self, u):
        low, _, _, _, _, arms = self.sequence(u)
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            turn = rot(-173 * arms)
            pole = turn @ unit(s * (0.89 + 0.19 * low), 1, 0)
            last = 1 - ramp(low / 0.957)
            m = turn @ rot(s * 75 * last, "Z") @ rot(71 * last) @ flat_frame(s, 2)
            wrist = (
                sh
                + turn
                @ unit(
                    s * (0.214 - 0.225 * sin(pi * low) + 0.184 * sin(pi * arms)),
                    -0.85 * sin(pi * low),
                    -1,
                )
                * 0.475
            )
            target = Vector((s * self.width, self.y, self.high))
            wrist = sh + (wrist.lerp(target, low**3) - sh).normalized() * (
                0.474 + 0.0056 * low**7 - 0.011 * sin(pi * low) ** 2
            )
            self.palm(side, wrist, pole, m @ unit(0, -1, 0), m @ unit(0, 0, -1), True)

    def measure(self, u, p, ids, patches, pen, contact):
        low, _, _, _, _, _ = self.sequence(u)
        if low > 0.9999:
            super().measure(u, p, ids, patches, pen, contact)
        for side, s in SIDES:
            for part in ("hand", "fore", "upper"):
                pen[part + " / knee." + side] = 1000 * patches[
                    part + "." + side
                ].overlap(patches["leg." + side])
        pen["legs"] = 1000 * patches["leg.L"].overlap(patches["leg.R"])

    def camera(self, scene):
        frame_camera(
            scene,
            (5.04, -2.39, 1.165),
            (0, 0.083, 1.124 if self.finish else 0.874),
            5.35 if self.finish else 4.04,
            68,
        )
