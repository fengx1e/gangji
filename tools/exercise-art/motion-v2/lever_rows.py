"""Separate seated, high and inclined rows, driven from the machine bearings."""

from bar_power import window
from batch_templates import unit
from lever_frame import Station, frame_station, side_arc
from mathutils import Vector
from rigging import SIDES
from variants import patch


class Row(Station):
    def configure(self):
        self.high = self.params["target"] == "upper_chest"
        self.low = self.grip == "supinated"
        self.split = self.layout == "split_lever"
        self.neutral = self.grip == "neutral"
        self.span = (
            0.263
            if self.high
            else 0.234
            if self.low
            else 0.274
            if not self.neutral
            else 0.231
        )
        if any("停1秒" in step for step in self.ex.steps):
            self.balanced = tuple(window(i, 0, 24, 54, 88) for i in range(90))
            self.poses = (1, 13, 38)

    def place(self, u):
        self.sit(
            u,
            lift=(8 - 11 * u) if self.high else -2,
            forward=10 - (12 if self.low else 15) * u,
        )

    def construct(self):
        pf = self.pf
        skin = self.cushion()
        if not self.high:
            post = self.rest(True, skin=skin)
        else:
            post = -0.308
            pf.box("Roller tower", (0.045, 0.045, 0.588), (0, post, 0.302))
            pf.box("Knee runner", (0.054, 0.511, 0.043), (0, -0.208, 0.023))
            for side, s in SIDES:
                leg = patch(self, "leg." + side)
                h = float(leg[abs(leg[:, 1] - post) < 0.032, 2].max()) + 0.06
                pad = pf.cyl(
                    "Roller", 0.058, 0.206, (s * 0.137, post, h), (0, 90, 0), "pad"
                )
                if s == 1:
                    pf.cyl("Roller axle", 0.016, 0.488, (0, post, h), (0, 90, 0))
                self.extra_contacts["knee." + side] = ("leg." + side, pad)

        front = -0.893 if self.high else -0.765
        xside = 0.474
        pf.box("Base tie", (xside * 2 + 0.185, 0.069, 0.047), (0, front, 0.024))
        pf.box("Longitudinal runner", (0.072, -front, 0.045), (0, front * 0.5, 0.025))
        for side, s in SIDES:
            x = xside * s
            a = Vector(
                (
                    self.span * s,
                    -0.468 if self.high else -0.628,
                    1.381 if self.high else 0.832,
                )
            )
            b = Vector(
                (
                    a.x,
                    -0.237 if self.high else -0.196 if self.low else -0.211,
                    0.887 if self.high else 0.738 if self.low else 0.832,
                )
            )
            center, theta = side_arc(a, b, -0.577 if self.high else 0.642)
            center.x = x
            r = self.rocker(side, center, theta)
            self.hub(center)
            stand = (x + s * 0.079, center.y, 0.039)
            pf.box("Base rail", (0.086, 1.167, 0.052), (stand[0], front + 0.492, 0.028))
            pf.place_frame_bar(
                "Standard", stand, (stand[0], stand[1], center.z), 0.036, "frame"
            )
            pf.place_frame_bar(
                "Diagonal",
                (stand[0], front, 0.045),
                (stand[0], stand[1], center.z * 0.734),
                0.023,
                "frame_mid",
            )
            j = self.handle(
                r,
                side,
                s,
                a,
                unit(0, 0, -1) if self.neutral else unit(1, 0, 0),
                self.neutral,
            )
            corner = Vector((0, j.y, j.z))
            self.link(r, (0, 0, 0), corner, 0.032)
            self.link(r, corner, j, 0.018, "steel")
            pf.cyl(
                "End joint",
                0.037,
                0.063,
                corner,
                (0, 90, 0),
                "frame_mid",
                parent=r.root,
            )
            if self.high:
                self.effort(
                    side,
                    s,
                    (0, -0.437, -0.133),
                    (0, 0.314, 0.042),
                    (x, front, 1.73),
                    (0, -1, 0),
                )
            else:
                self.effort(
                    side,
                    s,
                    (0, 0.249, -0.044),
                    (0, -0.172, -0.408),
                    (x, -0.81, 1.066),
                    (0, -1, 0),
                )
        if self.one:
            self.post_grip("R", (-0.134, -0.353, 0.846), (0, post))
            if self.high:
                pf.box("Brace post", (0.036, 0.046, 0.497), (0, post, 0.818))

    def pole(self, s, u):
        if self.high:
            return unit(0.432 * s, 0.83, -1.1)
        return unit(
            (0.303 if self.low else 0.343 if self.neutral else 0.628) * s, 0.493, -1
        )

    def free_arm(self, u):
        self.brace_post()

    def camera(self, scene):
        frame_station(scene, (5.52, 3.44, 1.46), (0, -0.496, 0.802), 76)
