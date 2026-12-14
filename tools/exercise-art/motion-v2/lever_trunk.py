"""Fit a torso roller to the seated spine before mounting the weight circuit."""

from math import atan2

import numpy as np
from assemblies import RADIUS, Grip
from bar_power import window
from batch_templates import unit
from freebody import rot
from lever_frame import Station, frame_station
from mathutils import Vector
from rigging import SIDES, palm_rotation
from studio import update
from variants import patch


def circle(a, m, b):
    """Solve a linearly driven arc through three support centres in YZ."""
    rows = np.array([a, m, b])[:, 1:]
    delta = rows[1:] - rows[0]
    squares = np.sum(rows * rows, axis=1)
    v = np.linalg.solve(2 * delta, squares[1:] - squares[0])
    c = Vector((0, *v))
    return c, atan2((a - c).cross(b - c).x, (a - c).dot(b - c))


class Roller(Station):
    def configure(self):
        self.front = self.ex.motion == "卷腹"
        self.radius = 0.054 if self.front else 0.069
        self.floor = 0 if self.front else 0.062
        self.foot_floor = dict.fromkeys(self.fixed, self.floor)
        if self.front:
            self.balanced = tuple(window(i, 0, 24, 54, 88) for i in range(90))
            self.poses = (1, 13, 38)

    def place(self, u):
        self.angle = (-3 + 39 * u) if self.front else -6 + 38 * u
        self.p.set_pelvis(
            (0, 0, self.base_z), pitch_deg=-3 + 8 * u if self.front else self.angle
        )
        hip = self.joint("upperleg01", "L")
        if not hasattr(self, "initial"):
            self.initial = hip.copy()
        self.rig.location += self.initial - hip
        update()
        self.p.set_spine(
            flex_x_deg=31 * u if self.front else 0,
            head_pitch_deg=10 * u if self.front else -4 * u,
        )
        for side, s in SIDES:
            self.p.set_clavicle(side, -2, 3 if self.front else 0)
        self.feet(
            {
                side: Vector(
                    (s * 0.161, -0.383 if self.front else -0.51, self.floor + 0.067)
                )
                for side, s in SIDES
            },
            {},
        )
        update()

    def fit(self, u):
        self.place(u)
        down = rot(self.angle) @ unit(0, 0, -1)
        normal = rot(self.angle) @ unit(0, -1 if self.front else 1, 0)
        shoulder = self.joint("upperarm01", "L")
        ref = Vector((0, shoulder.y, shoulder.z)) + down * (
            0.012 if self.front else 0.102
        )
        a = patch(self, "trunk")
        a = a[abs(a[:, 0]) < 0.125] - np.array(ref)
        d = a @ np.array(down)
        mask = abs(d) < self.radius
        depth = (
            (a[mask] @ np.array(normal)) + np.sqrt(self.radius**2 - d[mask] ** 2)
        ).max()
        return ref + normal * (float(depth) - 0.001)

    def construct(self):
        pf = self.pf
        a, m, b = [self.fit(t) for t in (0, 0.5, 1)]
        c, sweep = circle(a, m, b)
        self.place(0.0)
        self.cushion()
        r = self.rocker("central", c, sweep)
        self.chest_pad = pf.cyl(
            "Torso roller",
            self.radius,
            0.25,
            a - c,
            (0, 90, 0),
            "pad",
            48,
            0.009,
            r.root,
        )
        r.track(self.chest_pad)
        if self.front:
            self.front_grips(r, a)
        else:
            self.rest_grips()
        x = -0.527 if self.front else -0.455
        side = Vector((x, 0, 0))
        self.hub(c + side)
        pf.box("Main upright", (0.086, 0.087, c.z), (x - 0.065, c.y, c.z * 0.5))
        pf.box("Foot base", (0.077, 1.297, 0.052), (x - 0.065, -0.013, 0.027))
        pf.box("Base tie", (0.588, 0.077, 0.041), (x * 0.55, 0.041, 0.022))
        if self.front:
            p = a - c + Vector((-0.131, -0.225, -0.117))
            mid = Vector((x, p.y, p.z))
            self.link(r, a - c + Vector((-0.124, 0, 0)), p, 0.021)
            self.link(r, p, mid, 0.027)
        else:
            p = a - c + Vector((0, 0.116, 0))
            mid = p + side
            self.link(r, a - c, p, 0.028)
            self.link(r, p, mid, 0.022, "steel")
        self.link(r, mid, side, 0.032)
        eye = side + (
            Vector((0, -0.174, 0.194)) if self.front else Vector((0, 0.267, -0.079))
        )
        self.effort(
            "central",
            -1,
            None,
            eye,
            (x, 0.534, c.z + 0.557),
            (0, 1, 0),
            tower=1.471,
            origin=side,
        )
        if self.front:
            self.hooks()
        else:
            deck = pf.box(
                "Step", (0.548, 0.488, 0.062), (0, -0.574, 0.031), mat="rubber"
            )
            for side, s in SIDES:
                self.extra_contacts["step." + side] = ("foot." + side, deck)
            pf.box("Foot strut", (0.072, 0.494, 0.057), (0, -0.243, 0.028))

    def hooks(self):
        pf = self.pf
        y = -0.473
        xyz = patch(self, "foot.L")
        m = xyz[abs(xyz[:, 1] - y) < 0.044]
        z = float((m[:, 2] + np.sqrt(0.044**2 - (m[:, 1] - y) ** 2)).max()) - 0.001
        for side, s in SIDES:
            roll = pf.cyl(
                "Instep catch", 0.044, 0.161, (s * 0.165, y, z), (0, 90, 0), "pad"
            )
            self.extra_contacts["toe catch." + side] = ("foot." + side, roll)
        pf.cyl("Instep axle", 0.014, 0.529, (0, y, z), (0, 90, 0), "steel")
        pf.box("Foot strut", (0.062, -y, 0.043), (0, y * 0.5, 0.022))
        pf.box("Instep support", (0.056, 0.057, z), (0, y, z * 0.5))

    def front_grips(self, r, a):
        for side, s in SIDES:
            g = a + Vector((s * 0.187, -0.151, 0.038))
            self.handle(r, side, s, g, unit(0, 0, -1))
            self.link(
                r,
                a - r.anchor + Vector((s * 0.121, 0, 0)),
                g - r.anchor + Vector((0, 0, -0.09)),
                0.014,
                "steel",
            )

    def rest_grips(self):
        for side, s in SIDES:
            x = 0.279 * s
            target = self.pf.empty("Seat handle", (x, -0.216, 0.556))
            grip = self.pf.cyl(
                "Support", RADIUS, 0.239, target.location, (90, 0, 0), "grip"
            )
            self.pf.box("Support riser", (0.036, 0.035, 0.196), (x, -0.103, 0.458))
            self.pf.box("Support beam", (0.295, 0.036, 0.041), (x * 0.5, -0.103, 0.362))
            self.gear.grips[side] = Grip(target, grip, target)

    def path(self, side, s, u):
        if self.front:
            return super().path(side, s, u)
        axis = unit(0, 1, 0)
        turn = palm_rotation(self.rig, side, axis, unit(s * 0.095, 0, -1), s)
        return self.gear.grips[side].target.location, axis, turn, self.pole(s, u)

    def pole(self, s, u):
        return unit(s * 0.504, 0.264, -1) if self.front else unit(s * 0.669, 1, 0)

    def locate(self, u, paths):
        return [self.levers["central"].move(u)]

    def camera(self, scene):
        frame_station(
            scene, (5.135, -3.576 if self.front else 2.22, 1.274), (0, 0, 0.82), 72
        )
