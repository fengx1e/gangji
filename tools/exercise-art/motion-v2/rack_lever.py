"""Anchored rows and straight-arm holds. The heel pair defines the row arc."""

from math import atan2, degrees

from bar_power import ease, window
from batch_templates import bent_leg, unit
from freebody import rot
from mathutils import Vector
from rack_frame import Rack
from rigging import SIDES
from studio import frame_camera, update
from variants import patch


class Row(Rack):
    def configure(self):
        self.span = 0.297
        self.height = 0.927
        self.seated = True
        self.rack_span = 0.864
        self.overhead()
        self.fixed = dict.fromkeys(self.fixed, True)
        self.foot_floor = dict.fromkeys(self.fixed, 0.0)
        self.heel = 0.061
        self.place_at(71, 0)
        self.heel += 0.0004 - float(patch(self, "foot.L")[:, 2].min())
        self.place_at(71, 0)
        self.arms(0)
        # Intersect the shoulder's orbit around both planted heels with full reach.
        lo, hi = 56, 83
        for i in range(14):
            a = (lo + hi) * 0.5
            self.place_at(a, 0)
            r = (self.joint("upperarm01", "L") - self.wrist("L")).length
            if r < 0.484:
                lo = a
            else:
                hi = a
        self.start = lo
        self.end = 52.06
        self.balanced = tuple(window(i, 0, 23, 53, 89) for i in range(90))
        self.poses = (1, 13, 31)

    def place_at(self, a, u):
        self.trunk(-a - 2, 4 - 9 * u, 7 - 15 * u, head=5)
        center = 0.5 * (self.joint("upperleg01", "L") + self.joint("upperleg01", "R"))
        target = Vector((0, -0.832, self.heel))
        self.rig.location += target - center + rot(-a) @ Vector((0, 0, 0.808))
        update()
        self.ankle_targets = {}
        for side, s in SIDES:
            ankle = target + Vector((s * 0.081, 0, 0))
            self.ankle_targets[side] = ankle
            bent_leg(self.p, side, ankle, rot(-a) @ unit(0.07 * s, -1, 0), -51, 0.072)

    def place(self, u):
        self.place_at(self.start + u * (self.end - self.start), u)

    def arms(self, u):
        for side, s in SIDES:
            self.reach(side, unit(0.755 * s, -0.198, -1))
        update()

    def measure(self, u, p, ids, patches, pen, contact):
        from qa_check import signed

        super().measure(u, p, ids, patches, pen, contact)
        if u > 0.999999:
            contact["lower pec / bar"] = abs(
                1000 * signed(p[ids["trunk"]], self.rail).min()
            )

    def camera(self, scene):
        frame_camera(scene, (4.523, 5.697, 1.236), (0, -0.174, 0.776), 4.964, 69)


class Lever(Rack):
    def configure(self):
        self.reverse = self.params["core_variant"] == "back_lever"
        self.height = 1.5 if self.reverse else 2.171
        self.gap = 1.144
        if self.reverse:
            self.span = 0.26
        self.compact = True
        self.overhead()
        self.balanced = tuple(window(i, 0, 25, 64, 89) for i in range(90))
        self.poses = (1, 14, 36)
        if self.reverse:
            self.poses = (1, 15, 39)
            self.balanced = tuple(window(i, 0, 35, 54, 89) for i in range(90))
            self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")
        self.trunk(0, 7 if self.reverse else -2, 11 if self.reverse else -4)
        v = self.shoulders() - 0.5 * (
            self.joint("upperleg01", "L") + self.joint("upperleg01", "R")
        )
        self.level = -90 - degrees(atan2(-v.y, v.z))

    def place(self, u):
        tuck = 1 - ease(u, 0, 0.341) if self.reverse else 0
        t = ease(u, 0.341, 1) if self.reverse else u
        pitch = (
            (-180 + self.level * t + 15 * tuck)
            if self.reverse
            else -3 + (self.level + 3) * u
        )
        self.trunk(
            pitch,
            7 if self.reverse else -2,
            11 if self.reverse else -4,
            flex=54 * tuck,
            head=5 * (1 - u) + 9 * tuck,
        )
        y = (0.13 - 0.463 * t + 0.132 * tuck) if self.reverse else 0.05 + 0.256 * u
        self.turn = {
            side: rot((-39 if self.reverse else 34) * t) @ self.handles[side][-1]
            for side, s in SIDES
        }
        z = self.height_for(0, y, reach=0.484, turn=self.turn["L"])
        self.align(0, y, z)
        self.legs(
            (182 + 90 * t + 102 * tuck if self.reverse else 90 * u + 2),
            4 + 119 * tuck,
            0.057,
            39 - 16 * tuck,
        )

    def arms(self, u):
        for side, s in SIDES:
            self.reach(
                side,
                unit(0.851 * s, -1, 0) if self.reverse else unit(s, 0.132, -0.232),
                self.turn[side],
            )
        update()

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        if self.reverse:
            for side, s in SIDES:
                for part in ("foot.", "leg."):
                    pen[part + side + " / head"] = 1000 * patches[part + side].overlap(
                        patches["head"]
                    )
                    pen[part + side + " / forearm"] = 1000 * patches[
                        part + side
                    ].overlap(patches["fore." + side])
        if u > 0.999999:
            for side, s in SIDES:
                z = self.joint("upperarm01", side).z
                for part in ("upperleg01", "foot"):
                    contact["level / " + part + "." + side] = 1000 * abs(
                        z - self.joint(part, side).z
                    )

    def camera(self, scene):
        if self.reverse:
            frame_camera(scene, (4.39, 6.268, 1.17), (0, 0.148, 1.25), 6.385, 69)
        else:
            frame_camera(scene, (5.071, -6.21, 1.19), (0, -0.143, 1.119), 6.107, 68)
