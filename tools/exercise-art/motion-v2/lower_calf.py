"""Forefoot fulcrum and articulated knee, hip or shoulder pads."""

from math import radians, sin, sqrt

import numpy as np
from batch_templates import unit
from freebody import rot
from lower_station import Lower, tangent_z
from mathutils import Vector
from qa_check import signed
from rigging import SIDES
from studio import update


class Calf(Lower):
    def init_pose(self):
        self.seated = self.layout == "seated"
        self.bent = self.layout == "donkey"
        self.shrug = self.ex.motion == "耸肩"
        self.foot_y = -0.435 if self.seated else -0.032
        level = 0.105
        self.base_z = 0.613
        if self.shrug:
            self.hands = ()
            self.fixed = dict.fromkeys(self.fixed, True)
        self.tread = self.gear.platform(
            level,
            self.foot_y - (0.03 if self.shrug else 0.18),
            (0.533, 0.426 if self.shrug else 0.156),
        )
        self.extra_contacts.update(
            {"tread." + s: ("foot." + s, self.tread) for s, _ in SIDES}
        )
        self.lifts = []
        for u in np.linspace(0, 1, 9):
            self.place(float(u))
            pts = self.skin("foot.L")
            self.lifts.append(0.0008 - float(signed(pts, self.tread).min()))

    def place(self, u):
        tilt = 0 if self.shrug else -19 + 46 * u
        dy = 0.067 * sin(radians(tilt))
        dz = 0.158 * sin(radians(tilt))
        if len(self.lifts) == 9:
            dz += float(np.interp(u, np.linspace(0, 1, 9), self.lifts))
        a = {
            side: Vector((s * 0.131, self.foot_y - dy, 0.175 + dz)) for side, s in SIDES
        }
        if self.seated:
            self.p.set_pelvis((0, 0, self.base_z))
        else:
            self.p.set_pelvis(
                (0, 0.048 if self.bent else 0.008, 0.97 + dz),
                pitch_deg=69 if self.bent else 0,
            )
            delta = self.joint("upperleg01", "L") - a["L"]
            reach = (self.p.upper_leg_len + self.p.lower_leg_len) * 0.991
            self.rig.location.z += sqrt(reach**2 - delta.x**2 - delta.y**2) - delta.z
            self.p.set_spine(head_pitch_deg=-14 if self.bent else 0)
            for side, s in SIDES:
                self.p.set_clavicle(side, -4 + 21 * u if self.shrug else 0, 0)
        update()
        self.feet(a, dict.fromkeys(a, tilt))
        if self.shrug:
            for side, s in SIDES:
                sh = self.joint("upperarm01", side)
                self.p.pose_arm_relaxed(
                    side, sh + Vector((s * 0.139, -0.037, -0.454)), unit(s * 0.38, 1, 0)
                )

    def contact_skin(self):
        if self.seated:
            return self.skin("leg.L")
        if self.bent:
            return self.skin("trunk")
        p = self.skin("trunk", "upper.L")
        return p[(p[:, 0] > 0.093) & (p[:, 0] < 0.222)]

    def construct(self):
        if self.seated:
            self.cushion()
            self.side_grips(0.617)
            pivot = Vector((-0.362, 0.037, 0.609))
            y = -0.333
            self.eye = (
                (4.54, -3.29, 1.11)
                if self.params.get("cycle") == "paused"
                else (3.21, -4.77, 0.885)
            )
        elif self.bent:
            pivot = Vector((-0.375, 0.544, 0.92))
            y = 0.045
            self.eye = (4.26, 3.9, 1.44)
        else:
            pivot = Vector((-0.355, 0.58, 1.38))
            y = -0.033
            self.eye = (3.83, 4.99, 1.29) if not self.shrug else (3.71, 4.98, 1.92)
        radius = 0.071
        z = tangent_z(self.contact_skin(), y, radius)
        local = Vector((0, y, z)) - pivot
        turns = [0]
        times = np.linspace(0, 1, 11)
        for u in times[1:]:
            self.place(float(u))
            p = self.contact_skin()
            lo, hi = -28, 8
            for _ in range(15):
                angle = (lo + hi) * 0.5
                c = pivot + rot(angle) @ local
                if c.z > tangent_z(p, c.y, radius):
                    lo = angle
                else:
                    hi = angle
            turns.append(radians(angle))
        self.place(0)
        self.travel_curve = times, np.array(turns) / turns[-1]
        r = self.drive(pivot, turns[-1], 0.473)
        if self.seated or self.bent:
            pad = self.roller(r, (0, y, z), 0.434, radius)
            self.extra_contacts.update(
                {"thigh." + s: ("leg." + s, pad) for s, _ in SIDES}
                if self.seated
                else {"pelvic pad": ("trunk", pad)}
            )
        else:
            for side, s in SIDES:
                pad = self.roller(
                    r, (s * 0.158, y, z), 0.128, radius, "Shoulder pad", False
                )
                self.extra_contacts["shoulder." + side] = ("trunk", pad)
                end = Vector((s * 0.203, y, z)) - pivot
                behind = Vector((s * 0.203, 0.284, z)) - pivot
                self.link(r, end, behind)
                self.link(r, behind, (0, behind.y, behind.z))
            self.link(r, (0, 0, 0), (0, behind.y, behind.z))
        if not self.seated and not self.shrug:
            for side, s in SIDES:
                gy, gz = (-0.726, 0.899) if self.bent else (-0.389, 1.243)
                self.rail(
                    side,
                    (s * 0.228, gy, gz),
                    (0, 0, -1),
                    (0, -1, -0.14),
                    (0.56 * s, 0.2, -1),
                    0.274,
                    (s * 0.228, gy - 0.07, gz - 0.202),
                )
                self.pf.box(
                    "Grip column",
                    (0.053, 0.061, gz - 0.192),
                    (s * 0.228, gy - 0.07, (gz - 0.192) * 0.5),
                )
                self.pf.box(
                    "Side runner",
                    (0.072, pivot.y - gy + 0.143, 0.045),
                    (s * 0.228, (pivot.y + gy) * 0.5, 0.023),
                )
        if self.shrug:
            self.pf.box("Platform spine", (0.088, 0.717, 0.058), (0, 0.248, 0.029))
        self.pf.box(
            "Tread connector",
            (0.067, abs(self.foot_y) + 0.215, 0.041),
            (0, 0.5 * self.foot_y - 0.062, 0.022),
        )
