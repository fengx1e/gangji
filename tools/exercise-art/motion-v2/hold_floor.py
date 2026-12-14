"""Isometric floor support, reverse supports and dips."""

from math import atan2, degrees, pi, sin, sqrt

from bar_power import window
from batch_templates import bent_leg, unit
from freebody import FreeBody, flat_frame, rot, spread_hand
from mathutils import Vector
from push_floor import Press
from rigging import SIDES
from studio import frame_camera, update
from variants import patch

HOLD = tuple(window(i, 0, 18, 70, 89) for i in range(90))


class High(Press):
    balanced = HOLD
    poses = (1, 10, 20)

    def setup(self):
        self.one = self.mode == "unilateral"
        if self.one:
            self.skin_patches = ("leg.R",)
        self.ankle = 0.1632
        self.kneel = self.spider = self.archer = self.tap = self.single = False
        self.sep = 0.248 if self.one else 0.057
        self.toe = 0.71
        self.high = 0.0274
        self.offset = 0
        self.width = 0.224
        self.bottom = 0.353
        self.outward = 4
        self.pole = 0.82
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        self.measure_span()
        self.geometry()

    def phases(self, u):
        return 0 if self.one else 0.148 * (1 - u), 0, 0

    def arms(self, u):
        for side, s in SIDES:
            flat = flat_frame(s, self.outward)
            target = Vector((s * self.width, self.y, self.high))
            pole = unit(0.82 * s, 1, 0)
            if self.one and side == "R":
                sh = self.joint("upperarm01", side)
                target = sh + rot(74 * u) @ (target - sh)
                target.x += 0.137 * s * sin(pi * u)
                target.z += 0.046 * sin(pi * u)
                target.x += 0.009 * s * u
                target.y -= 0.017 * u
                pole = rot(74 * u) @ pole + Vector((1.48 * s * u, 0, 0))
                flat = (
                    rot(-29 * u) @ rot(s * 181 * u, "Z") @ rot(-s * 83 * u, "Y") @ flat
                )
            self.palm(
                side, target, pole, flat @ unit(0, -1, 0), flat @ unit(0, 0, -1), True
            )

    def camera(self, scene):
        if self.one:
            frame_camera(scene, (-4.58, -2.84, 2.56), (0, 0.019, 0.354), 3.86, 68)
        else:
            super().camera(scene)

    def measure(self, u, p, ids, patches, pen, contact):
        for side, s in SIDES:
            if self.one and side == "R" and u > 0.001:
                pen["hand / thigh"] = 1000 * patches["hand.R"].overlap(patches["leg.R"])
                if u > 0.996:
                    contact["hand / thigh"] = 1000 * min(
                        patches["leg.R"].bvh.find_nearest(v)[3]
                        for v in p[ids["hand.R"]][::12]
                    )
                continue
            contact["palm." + side] = 1000 * abs(float(p[ids["hand." + side], 2].min()))


class Low(FreeBody):
    open_palm = True
    balanced = HOLD
    poses = (1, 10, 20)

    def setup(self):
        self.braced = bool(self.ex.weights.get("gluteal"))
        self.front = -0.452
        self.high = 0.282
        self.ankles = {side: Vector((0.064 * s, 0.769, 0.1632)) for side, s in SIDES}
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        self.ground_contacts = ("hand.L", "hand.R", "fore.L", "fore.R")

    def place(self, u):
        t = (0.129 if self.braced else 1) * (1 - u)
        a = degrees(atan2(1.199, 0.12)) - 9.48 - 9.1 * t
        self.p.set_pelvis((0, 0, 0.4), pitch_deg=a)
        self.p.set_spine(flex_x_deg=4 * u, head_pitch_deg=-7)
        sh = (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        self.rig.location += Vector((0, self.front, self.high)) - sh
        update()
        hip = self.joint("upperleg01", "L")
        foot = self.ankles["L"]
        self.rig.location.y += (
            foot.y
            - sqrt(0.8074**2 - (hip.z - foot.z) ** 2 - (hip.x - foot.x) ** 2)
            - hip.y
        )
        update()
        for side, s in SIDES:
            bent_leg(self.p, side, self.ankles[side], unit(0.047 * s, 0, -1), 41, 0.036)

    def arms(self, u):
        for side, s in SIDES:
            m = flat_frame(s, 0)
            self.palm(
                side,
                (0.199 * s, self.front - 0.246, 0.0274),
                unit(s * 0.11, 0, -1),
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )

    def camera(self, scene):
        frame_camera(scene, (5.17, -2.35, 0.997), (0, -0.023, 0.264), 4.024, 68)


class Reverse(FreeBody):
    open_palm = True
    ground_contacts = ("hand.L", "hand.R")

    def setup(self):
        self.dip = self.params["cycle"] != "hold"
        self.crab = self.dip and "屈膝" in self.ex.steps[0]
        self.y = 0.299 if self.crab else 0.386
        self.width = 0.269
        self.ankles = {
            side: Vector(
                (
                    s * (0.129 if self.crab else 0.064),
                    -0.432 if self.crab else -0.791,
                    0.067,
                )
            )
            for side, s in SIDES
        }
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        if self.dip:
            self.balanced = "circuit"
            self.poses = (1, 26, 51)
        else:
            self.balanced = HOLD
            self.poses = (1, 10, 20)
        self.place(0)
        for side, s in SIDES:
            self.ankles[side].z += 0.0007 - float(
                patch(self, "foot." + side)[:, 2].min()
            )

    def phases(self, u):
        if not self.dip:
            return u, 0.0
        return window(u, 0, 0.278, 0.813, 1), window(u, 0.31, 0.537, 0.582, 0.804)

    def place(self, u):
        up, down = self.phases(u)
        if self.crab:
            angle = -32 - 19 * up - 10 * down
            a = Vector((0, 0.019, 0.061 + 0.118 * up - 0.12 * down))
        else:
            angle = -31 - 43 * up - 9 * down
            a = Vector(
                (
                    0,
                    0,
                    0.042
                    + (0.015 * (1 - up) ** 3 if not self.dip else 0)
                    + 0.274 * up
                    - 0.105 * down,
                )
            )
        self.p.set_pelvis(a, pitch_deg=angle)
        self.p.set_spine(head_pitch_deg=6 + 14 * up)
        if not self.crab:
            hip = self.joint("upperleg01", "L")
            foot = self.ankles["L"]
            self.rig.location.y += (
                foot.y
                + sqrt(0.807**2 - (hip.z - foot.z) ** 2 - (hip.x - foot.x) ** 2)
                - hip.y
            )
            update()
        if self.dip:
            self.feet(
                self.ankles,
                dict.fromkeys(self.fixed, 0 if self.crab else -62),
                0.056,
                0.023,
            )
        else:
            for side, s in SIDES:
                bent_leg(
                    self.p, side, self.ankles[side], unit(0.04 * s, 0, 1), 0, 0.023
                )

    def arms(self, u):
        for side, s in SIDES:
            m = flat_frame(s, 9)
            self.palm(
                side,
                (self.width * s, self.y, 0.0274),
                unit(s * 0.84, 1, -0.021),
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )

    def camera(self, scene):
        frame_camera(
            scene,
            (5.77, -1.83, 1.52),
            (0, 0.008 if self.crab else -0.071, 0.376),
            3.12 if self.crab else 4.08,
            68,
        )
