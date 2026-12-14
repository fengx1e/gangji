"""Hex bar lift, two strides and controlled set-down with a tracking camera."""

from math import cos, pi, sin

from bar_lifts import Pull
from batch_templates import ramp
from mathutils import Vector
from rigging import SIDES, lock
from studio import update


class Carry(Pull):
    balanced = "circuit"
    poses = (1, 35, 57)

    def setup(self):
        self.action = "deadlift"
        self.hex = True
        self.sumo = self.snatch = self.rack = self.hack = self.rdl = self.deficit = (
            False
        )
        self.half = 0.317
        self.radius = 0.225
        self.lift = 0.0
        self.tall = 0.866
        self.ankles = {side: Vector((s * self.width, 0, 0.067)) for side, s in SIDES}
        self.place(0)
        self.legs()
        self.anchors = {
            side: lock(self.p, self.pf, "foot." + side) for side, s in SIDES
        }

    def stride(self, u, sign):
        a = max(0, min(1, (u - 0.202) / 0.58))
        phase = 3 * pi * a
        mag = min(ramp(a * 5), ramp((1 - a) * 5))
        return sign * 0.144 * mag * cos(phase), max(0, -sign * sin(phase)) * 0.082 * mag

    def sample(self, u):
        t = min(ramp(u / 0.2), ramp((1 - u) / 0.199))
        a = max(0, min(1, (u - 0.20) / 0.59))
        self.tall = 0.866 - min(ramp(a * 5), ramp((1 - a) * 5)) * 0.053
        for side, s in SIDES:
            dy, dz = self.stride(u, s)
            self.ankles[side] = Vector((s * self.width, dy, 0.067 + dz))
            self.anchors[side].location = self.ankles[side]
        if hasattr(self, "top"):
            del self.top
        items = Pull.sample(self, t)
        update()
        return [*items, *self.anchors.values()]

    def foot_measurements(self, u, side):
        return self.anchors[side], self.stride(u, 1 if side == "L" else -1)[1]


class HexShrug(Carry):
    poses = (1, 25, 47)

    def sample(self, u):
        from bar_power import window

        a = window(u, 0, 0.266, 0.734, 0.978)
        lift = window(u, 0.293, 0.496, 0.564, 0.716)
        for side, s in SIDES:
            self.p.set_clavicle(
                side, lift_deg=-3 * a + 22 * lift, forward_deg=(2 * a - 4 * lift)
            )
        if hasattr(self, "top"):
            del self.top
        return Pull.sample(self, a)

    def foot_measurements(self, u, side):
        return self.anchors[side], 0
