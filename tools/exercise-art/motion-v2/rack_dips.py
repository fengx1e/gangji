"""Straight, parallel, loaded and counterbalanced support."""

from bar_power import window
from batch_templates import bent_leg, unit
from mathutils import Vector
from rack_frame import Rack
from rigging import SIDES
from studio import frame_camera, update


class Dips(Rack):
    def configure(self):
        self.straight = self.params["equipment"] == "pullup_bar"
        self.is_hold = self.params.get("cycle") == "hold"
        if self.straight:
            self.height = 1.257
            self.gap = 0.71
            self.crossbar()
        else:
            self.dip_frame(0.825 if self.is_hold else 1.293)
            if self.suspended:
                self.add_plate(True)
            elif self.assisted:
                self.assist(True)
            elif self.is_hold:
                self.balanced = tuple(window(i, 0, 18, 65, 89) for i in range(90))
                self.poses = (1, 10, 26)
            else:
                self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")

    def crossbar(self):
        from assemblies import RADIUS

        pf = self.pf
        bar = pf.cyl(
            "Straight support", RADIUS, 2 * self.gap, (0, 0, self.height), (0, 90, 0)
        )
        self.rail = bar
        for side, s in SIDES:
            x = s * self.gap
            pf.box("Foot", (0.101, 1.164, 0.055), (x, 0, 0.0275))
            pf.box(
                "Support",
                (0.062, 0.062, self.height - 0.021),
                (x, 0, self.height / 2 + 0.021),
            )
            pf.cyl(
                "Collar", 0.037, 0.099, (x, 0, self.height), (0, 90, 0), mat="frame_mid"
            )
            self.anchor(
                side,
                (s * self.span, 0, self.height),
                bar,
                unit(s, 0, 0),
                unit(0, -1, -0.778),
            )
        update()

    def place(self, u):
        if self.is_hold:
            self.hold(u)
            return
        if self.straight:
            self.trunk(12 + 22 * u, -10 + 14 * u, -2 - 6 * u, head=-11)
            y = 0.083 - 0.078 * u
            high = self.height_for(0, 0.083, reach=0.484, below=False)
            low = self.height + 0.248
            self.align(0, y, high + (low - high) * u)
            self.legs(17 + 4 * u, 6, 0.058, 28)
        else:
            self.trunk(14 + 12 * u, -10 + 16 * u, 1 - 7 * u, head=-14)
            y = -0.042 - 0.163 * u
            high = self.height_for(0, -0.042, reach=0.483, below=False)
            low = self.wrist("L").z + 0.228
            self.align(0, y, high + (low - high) * u)
            if self.assisted:
                self.legs(0, 98, 0.108, -5)
            elif self.suspended:
                self.legs(8, 58, 0.041)
            else:
                self.cross()

    def hold(self, u):
        self.trunk(0, 1 - 12 * u, 3)
        high = self.height_for(0, -0.009, reach=0.4839, below=False)
        self.align(0, -0.041 + 0.032 * u, 1.25 + u * (high - 1.25))
        self.ankle_targets = {}
        for side, s in SIDES:
            a = Vector((0.102 * s, -0.034 + 0.341 * u * u, 0.067 + 0.264 * u))
            self.ankle_targets[side] = a
            bent_leg(self.p, side, a, unit(s * 0.14, -1, 0), 49 * u, 0.061)

    def arms(self, u):
        for side, s in SIDES:
            self.reach(
                side,
                unit(
                    s * (0.69 if self.straight else 0.338 if self.is_hold else 0.571),
                    1,
                    -0.077,
                ),
            )
        update()

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        if self.is_hold and u < 0.00001:
            for side, s in SIDES:
                contact["floor / foot." + side] = 1000 * abs(
                    p[ids["foot." + side], 2].min()
                )
        if self.straight and u > 0.999999:
            from qa_check import signed

            contact["chest / rail"] = 1000 * abs(
                signed(p[ids["trunk"]], self.rail).min()
            )
        if not self.straight and not self.is_hold and u > 0.999999:
            for side, s in SIDES:
                lift = (
                    self.joint("upperarm01", side) - self.joint("lowerarm01", side)
                ).z
                contact["upper arm above horizontal." + side] = 1000 * max(lift, 0)

    def camera(self, scene):
        if self.is_hold:
            frame_camera(scene, (5.2, -4.04, 1.13), (0, 0.074, 0.882), 4.266, 68)
        elif self.assisted:
            frame_camera(scene, (6.851, -1.192, 1.15), (0, -0.06, 1.064), 5.543, 71)
        elif self.straight:
            frame_camera(scene, (5.615, -4.5, 0.857), (0, 0.025, 1.071), 5.336, 70)
        else:
            frame_camera(scene, (5.1, -3.725, 0.853), (0, 0.049, 1.074), 5.247, 70)
