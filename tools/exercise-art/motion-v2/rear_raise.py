"""Glute-ham raise on a fixed footplate and a split knee bolster."""

import numpy as np
from batch_templates import bent_leg
from freebody import rot
from rear_frame import Station, X, Y, Z, tangent
from rigging import SIDES, signal
from studio import update


def settle(t):
    """Ease into the change from hip rotation to knee rotation."""
    if t <= 0:
        return 0
    if t >= 0.24:
        return t
    q = t / 0.24
    return t * q * (2 - q)


class Raise(Station):
    def init(self):
        self.eye = (5.06, 1.87, 1.66)
        self.focus = (0, -0.086, 0.883)
        self.knee = Z * 0.977
        self.split = signal(19, False, True)
        self.shin = rot(102) @ -Z

    def place(self, u):
        angle = 90 - 71 * settle((u - self.split) / (1 - self.split))
        hinge = 74 * settle((self.split - u) / self.split)
        up = rot(angle) @ Z
        self.set_hips(self.knee + up * self.p.upper_leg_len, angle + hinge)
        self.p.set_spine(head_pitch_deg=-hinge * 0.065)
        for side, s in SIDES:
            hip = self.joint("upperleg01", side)
            a = self.knee + X * hip.x + self.shin * self.p.lower_leg_len
            self.ankles[side] = a
            bent_leg(self.p, side, a, -up, 95, 0)
        update()

    def construct(self):
        pf = self.pf
        leg = self.skin("leg.L", "leg.R")
        feet = self.skin("foot.L", "foot.R")
        y = float(feet[:, 1].max()) + 0.025
        z = self.ankles["L"].z
        tread = pf.box(
            "Heel plate", (0.493, 0.047, 0.438), (0, y, z - 0.04), mat="frame_mid"
        )
        base = self.knee + self.shin * (self.p.lower_leg_len - 0.113)
        for label, n in [("top", Z), ("under", -Z)]:
            c = base + n * tangent(np.concatenate((leg, feet)), base, Y, n, 0.056)
            pad = pf.cyl(
                "Ankle " + label, 0.056, 0.405, c, (0, 90, 0), "pad", 48, 0.004
            )
            pf.cyl("Axle", 0.018, 0.49, c, (0, 90, 0), "steel")
            for side, s in SIDES:
                self.extra_contacts[label + "." + side] = ("leg." + side, pad)
                pf.place_frame_bar(
                    "Bearing", c + X * s * 0.226, (s * 0.226, y, c.z), 0.021
                )
        pivot = self.knee + Y * 0.032
        c = pivot - Z * tangent(leg, pivot, Y, -Z, 0.139)
        for side, s in SIDES:
            pad = pf.cyl(
                "Knee bolster",
                0.139,
                0.205,
                c + X * (s * 0.116),
                (0, 90, 0),
                "pad",
                56,
                0.014,
            )
            self.extra_contacts["knee." + side] = ("leg." + side, pad)
            self.extra_contacts["tread." + side] = ("foot." + side, tread)
        pf.cyl("Spindle", 0.029, 0.478, c, (0, 90, 0), "steel")
        pf.box("Cradle", (0.459, 0.197, 0.058), c - Z * 0.155)
        root = c - Z * 0.176
        self.footing(-0.288, y + 0.097)
        pf.place_frame_bar("Support", root, (0, -0.197, 0.031), 0.047)
        pf.place_frame_bar(
            "Rear upright", (0, y + 0.03, z + 0.078), (0, y + 0.03, 0.031), 0.038
        )
        pf.place_frame_bar("Slide", root, (0, y + 0.032, root.z), 0.038)
        pf.place_frame_bar(
            "Base tie", (0, -0.107, 0.052), (0, y + 0.031, root.z), 0.024
        )

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        for side, _ in SIDES:
            k = self.joint("lowerleg01", side)
            contact["knee axis." + side] = 1000 * (k - self.knee - X * k.x).length
