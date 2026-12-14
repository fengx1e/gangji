"""Sustained plank lines and unsupported hips in a bench dip."""

from math import sqrt

from bar_power import window
from batch_templates import bent_leg, unit
from freebody import FreeBody, flat_frame, spread_hand
from mathutils import Vector
from push_floor import Press
from rigging import SIDES
from studio import frame_camera
from variants import patch


class Hold(Press):
    def setup(self):
        self.params = dict(self.params, grip_width="shoulder")
        super().setup()

    def calibrate(self):
        self.elbow = self.params["support"] == "elevated_feet"
        self.base = 0.121 if self.elbow else 0.0
        self.deck = 0 if self.elbow else 0.422
        self.high = 0.028 + self.deck
        self.ankle = 0.164 + self.base
        self.width = 0.21 if self.elbow else 0.233
        self.offset = -0.246 if self.elbow else -0.143
        self.sep = 0.054
        self.measure_span()
        self.balanced = tuple(window(t, 0, 19, 71, 89) for t in range(90))
        for _ in range(2):
            self.start = 0.278 if self.elbow else self.high + 0.459
            self.bottom = self.start + (0.004 if self.elbow else 0.002)
            self.y = (
                self.toe
                - sqrt(self.span**2 - (self.start - self.ankle) ** 2)
                + self.offset
            )
            self.place(0.0)
            self.arms(0.0)
            self.high += self.deck + 0.0005 - float(patch(self, "hand.L")[:, 2].min())
            self.ankle += self.base + 0.0006 - float(patch(self, "foot.L")[:, 2].min())
        self.extra_contacts = {}
        if self.elbow:
            top = self.gear.platform(self.base, self.toe - 0.116, (0.649, 0.354))
            for side, _ in SIDES:
                self.foot_floor[side] = self.base
                self.extra_contacts["raised foot." + side] = ("foot." + side, top)
            self.ground_contacts = ["fore.L", "fore.R", "hand.L", "hand.R"]
        else:
            pad = self.gear.platform(self.deck, self.y - 0.105, (0.87, 0.356))
            for side, _ in SIDES:
                self.extra_contacts["hands." + side] = ("hand." + side, pad)

    def arms(self, u):
        for side, s in SIDES:
            m = flat_frame(s, -13 if self.elbow else 0)
            pole = (
                unit(s * 0.08, 0.147, -1) if self.elbow else unit(s * 0.745, 1, 0.036)
            )
            self.palm(
                side,
                (s * self.width, self.y, self.high),
                pole,
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )

    def measure(self, u, p, ids, patches, pen, contact):
        if self.elbow:
            contact["line"] = abs(self.joint("upperarm01", "L").z - self.ankle) * 1000

    def camera(self, scene):
        frame_camera(
            scene,
            (5.673, -2.394, 1.663),
            (0, -0.026, 0.376 if self.elbow else 0.543),
            4.285 if self.elbow else 3.833,
            67,
        )


class Dip(FreeBody):
    open_palm = True

    def setup(self):
        self.h = 0.442
        self.top = self.gear.platform(self.h, 0.167, (0.875, 0.334))
        self.extra_contacts = {}
        self.pad = 0.028
        self.heel = 0.051
        for side, s in SIDES:
            spread_hand(self.p, side, s)
            self.extra_contacts["grip." + side] = ("hand." + side, self.top)
        for _ in range(2):
            self.place(0)
            self.arms(0)
            self.heel += 0.0006 - float(patch(self, "foot.L")[:, 2].min())
            self.pad += self.h + 0.0004 - float(patch(self, "hand.L")[:, 2].min())

    def place(self, u):
        self.p.set_pelvis(
            (0, -0.142 - 0.021 * u, 0.461 - 0.176 * u), pitch_deg=-8 - 2 * u
        )
        self.p.set_spine(head_pitch_deg=9)
        self.ankle_targets = {}
        for side, s in SIDES:
            a = Vector((s * 0.103, -0.881, self.heel))
            self.ankle_targets[side] = a
            bent_leg(self.p, side, a, unit(0.094 * s, -0.128, 1), -45, 0.064)

    def arms(self, u):
        for side, s in SIDES:
            m = flat_frame(s, 2)
            self.palm(
                side,
                (s * 0.285, 0.052, self.h + self.pad),
                unit(s * 0.537, 1, 0.108),
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )

    def camera(self, scene):
        frame_camera(scene, (5.485, -3.482, 1.427), (0, -0.278, 0.519), 3.181, 68)
