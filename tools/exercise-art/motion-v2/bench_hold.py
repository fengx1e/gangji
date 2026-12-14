"""Sustained plank lines and unsupported hips in a bench dip."""

from math import sqrt

from bar_power import window
from batch_templates import bent_leg, unit
from freebody import FreeBody, flat_frame, spread_hand
from mathutils import Vector
from push_floor import Press
from qa_check import signed
from rigging import SIDES
from studio import frame_camera
from variants import patch


class Hold(Press):
    def setup(self):
        self.params = dict(self.params, grip_width="shoulder")
        super().setup()

    def calibrate(self):
        self.feet_up = self.params["support"] == "elevated_feet"
        self.base = 0.119 if self.feet_up else 0.0
        self.deck = 0 if self.feet_up else 0.422
        self.high = 0.028 + self.deck
        self.ankle = 0.164 + self.base
        self.width = 0.211 if self.feet_up else 0.233
        self.offset = -0.247 if self.feet_up else -0.143
        self.sep = 0.054
        self.measure_span()
        self.balanced = tuple(window(t, 0, 19, 71, 89) for t in range(90))
        for _ in range(2):
            self.start = 0.279 if self.feet_up else self.high + 0.459
            self.bottom = self.start + (0.003 if self.feet_up else 0.002)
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
        if self.feet_up:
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
            m = flat_frame(s, -13 if self.feet_up else 0)
            pole = (
                unit(s * 0.033, 0.077, -1)
                if self.feet_up
                else unit(s * 0.745, 1, 0.036)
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
        if self.feet_up:
            for side, _ in SIDES:
                contact["shoulder over elbow." + side] = (
                    self.joint("upperarm01", side) - self.joint("lowerarm01", side)
                ).xy.length * 1000
            contact["line"] = abs(self.joint("upperarm01", "L").z - self.ankle) * 1000

    def camera(self, scene):
        frame_camera(
            scene,
            (5.673, -1.52, 0.804) if self.feet_up else (5.673, -2.394, 1.663),
            (0, -0.046, 0.308 if self.feet_up else 0.543),
            4.537 if self.feet_up else 3.833,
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


class Plyometric(Press):
    correction_times = (
        0.08,
        0.12,
        0.146,
        0.175,
        0.193,
        0.237,
        0.263,
        0.30,
        0.327,
        0.364,
        0.401,
        0.446,
        0.495,
        0.561,
        0.645,
        0.691,
        0.76,
        0.828,
        0.866,
        0.92,
    )

    def correct_fold(self, body, pose, u, delta):
        if 0.08 <= u <= 0.302:
            from cable_fold import elbow_relief

            elbow_relief(self, body, pose, delta)

    balanced = "circuit"
    poses = (1, 18, 45)

    def calibrate(self):
        self.sep = 0.073
        self.measure_span()
        self.box = 0.298
        self.ankle = 0.164 + self.box
        self.rise = 0.078
        self.pad = 0.028
        self.start = 0.513
        self.bottom = 0.181
        self.y = self.toe - sqrt(self.span**2 - (self.start - self.ankle) ** 2) + 0.026
        for _ in range(2):
            self.place(0)
            self.arms(0)
            self.pad += 0.0006 - float(patch(self, "hand.L")[:, 2].min())
            self.ankle += self.box + 0.0007 - float(patch(self, "foot.L")[:, 2].min())
        top = self.gear.platform(self.box, self.toe - 0.098, (0.638, 0.373))
        self.foot_floor = dict.fromkeys(self.fixed, self.box)
        self.extra_contacts = {
            "feet." + side: ("foot." + side, top) for side, _ in SIDES
        }
        self.blocks = {}
        for side, s in SIDES:
            self.blocks[side] = self.pf.pad(
                "Catch riser",
                (0.158, 0.267, self.rise),
                (s * 0.393, self.y - 0.071, self.rise / 2),
            )

    def cycle(self, u):
        from free_jumps import arc

        catch = window(u, 0.364, 0.469, 0.696, 0.784)
        lift = (
            self.rise * window(u, 0.327, 0.416, 0.73, 0.836)
            + 0.102 * arc(u, 0.327, 0.495)
            + 0.106 * arc(u, 0.648, 0.836)
        )
        bend = (
            0.277 * window(u, 0.008, 0.188, 0.201, 0.331)
            + 0.273 * window(u, 0.433, 0.562, 0.571, 0.676)
            + 0.232 * window(u, 0.775, 0.861, 0.871, 0.998)
        )
        z = 0.499 + lift - 0.046 * catch - bend
        return catch, lift, z

    def phases(self, u):
        return (self.start - self.cycle(u)[2]) / (self.start - self.bottom), 0, 0

    def arms(self, u):
        catch, h, _ = self.cycle(u)
        self.high = self.pad + h
        self.width = 0.205 + 0.188 * catch
        self.pole = 0.528 + 0.87 * catch
        return super().arms(u)

    def measure(self, u, p, ids, patches, pen, contact):
        for side, s in SIDES:
            hand = p[ids["hand." + side]]
            if u <= 0.327 or u >= 0.836:
                contact["landing." + side] = 1000 * abs(float(hand[:, 2].min()))
            if 0.495 <= u <= 0.648:
                contact["block." + side] = 1000 * abs(
                    float(signed(hand, self.blocks[side]).min())
                )

    def camera(self, scene):
        frame_camera(scene, (4.93, -4.639, 1.827), (0, 0.003, 0.353), 3.881, 68)
