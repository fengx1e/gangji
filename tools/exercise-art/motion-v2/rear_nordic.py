"""Fixed knees and ankle reactions, with an open-hand catch on the way down."""

from math import sqrt

import numpy as np
from bar_power import ease
from batch_templates import bent_leg, unit
from freebody import flat_frame, rot, spread_hand
from mathutils import Vector
from rear_frame import Station, Y, Z, tangent
from rigging import SIDES
from studio import update


class Nordic(Station):
    open_palm = True
    balanced = "tempo"

    def init(self):
        self.assisted = self.params["cycle"] == "eccentric"
        self.eye = (5.2, -2.46, 1.58)
        self.focus = (0, -0.19, 0.531)
        self.pad = 0.052
        self.h = self.pad + 0.06
        self.z = self.pad + 0.067
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        self.place(0)
        self.h += self.pad + 0.006 - float(self.skin("leg.L")[:, 2].min())
        self.place(0)
        self.z += self.pad + 0.001 - float(self.skin("foot.L")[:, 2].min())

    def place(self, u):
        angle = 75 * u
        up = rot(angle) @ Z
        knee = Z * self.h
        self.set_hips(knee + up * self.p.upper_leg_len, angle)
        self.p.set_spine(head_pitch_deg=-3 * u)
        for side, s in SIDES:
            hip = self.joint("upperleg01", side)
            a = Vector(
                (hip.x, sqrt(self.p.lower_leg_len**2 - (self.z - self.h) ** 2), self.z)
            )
            self.ankles[side] = a
            bent_leg(self.p, side, a, -up, 178, 0.014)
        update()

    def arms(self, u):
        approach = ease(u, 0.387, 0.888)
        for side, s in SIDES:
            shoulder = self.joint("upperarm01", side)
            m = rot(75 * u)
            ready = shoulder + m @ Vector((s * 0.007, -0.241, -0.065))
            touch = Vector((s * 0.251, -0.735, 0.029))
            f = rot(-90 + 75 * u + (90 - 75 * u) * approach) @ flat_frame(s, 4)
            self.palm(
                side,
                ready.lerp(touch, approach),
                m @ unit(s * 0.71, 0, -1),
                f @ -Y,
                f @ -Z,
                True,
            )

    def construct(self):
        pf = self.pf
        self.mat = pf.pad(
            "Knee pad", (0.547, 0.872, self.pad), (0, 0.305, self.pad * 0.5)
        )
        for side, _ in SIDES:
            self.extra_contacts["knee." + side] = ("leg." + side, self.mat)
            self.extra_contacts["instep." + side] = ("foot." + side, self.mat)
        if self.assisted:
            from rear_assist import Spotter

            self.partner = Spotter(self)
            return
        c = self.ankles["L"] - Y * 0.128
        c += Z * tangent(self.skin("leg.L"), c, Y, Z, 0.072)
        c.z += 0.004
        c.x = 0
        self.roll = pf.cyl(
            "Ankle bolster", 0.072, 0.458, c, (0, 90, 0), "pad", 48, 0.006
        )
        pf.box("Lock base", (0.653, 0.103, 0.036), (0, c.y, 0.018))
        pf.cyl("Pin", 0.022, 0.624, c, (0, 90, 0), "steel")
        for side, s in SIDES:
            self.extra_contacts["roller." + side] = ("leg." + side, self.roll)
            pf.box(
                "Strut",
                (0.044, 0.061, c.z + 0.024),
                (s * 0.293, c.y, c.z * 0.5 + 0.011),
            )
            pf.box("Foot rail", (0.052, 0.549, 0.034), (s * 0.293, 0.285, 0.017))

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        for side, _ in SIDES:
            k = self.joint("lowerleg01", side)
            skin = p[ids["leg." + side]]
            contact["kneecap." + side] = (
                abs(float(skin[abs(skin[:, 1]) < 0.09, 2].min()) - self.pad) * 1000
            )
            contact["knee axis." + side] = 1000 * sqrt(k.y**2 + (k.z - self.h) ** 2)
            if u >= 0.888:
                hand = p[ids["hand." + side]]
                contact["catch." + side] = abs(float(hand[:, 2].min())) * 1000
                wrist = self.joint("wrist", side)
                heel = hand[np.linalg.norm(hand - np.array(wrist), axis=1) < 0.073]
                contact["palm heel." + side] = abs(float(heel[:, 2].min())) * 1000
