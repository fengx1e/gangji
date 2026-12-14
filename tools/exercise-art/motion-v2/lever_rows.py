"""Separate seated, high and inclined rows, driven from the machine bearings."""

from bar_power import window
from batch_templates import unit
from lever_frame import Station, frame_station, side_arc
from mathutils import Vector
from rigging import SIDES
from studio import update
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
        self.coupled = self.neutral and not self.split
        if self.coupled:
            self.span = 0.245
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
            pf.box("Roller tower", (0.045, 0.045, 0.634), (0, post, 0.321))
            pf.box("Knee runner", (0.054, 0.511, 0.043), (0, -0.208, 0.023))
            for side, s in SIDES:
                leg = patch(self, "leg." + side)
                # Locate the tangent point of the cylindrical pad rather than
                # the highest vertex in a strip, which can leave daylight.
                import numpy as np

                sample = leg[
                    (abs(leg[:, 1] - post) < 0.058)
                    & (abs(leg[:, 0] - s * 0.137) < 0.091)
                ]
                h = (
                    float(
                        (
                            sample[:, 2]
                            + np.sqrt(0.058**2 - (sample[:, 1] - post) ** 2)
                        ).max()
                    )
                    - 0.002
                )
                pad = pf.cyl(
                    "Roller", 0.058, 0.182, (s * 0.137, post, h), (0, 90, 0), "pad"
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
            center, theta = side_arc(
                a, b, -0.577 if self.high else 0.754 if self.coupled else 0.642
            )
            center.x = x
            r = self.rocker(side, center, theta)
            self.hub(center)
            if self.coupled and s == 1:
                self.link(r, (0, 0, 0), (-2 * x, 0, 0), 0.034, "steel")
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
                    (0, 0.251, -0.266 if self.coupled else -0.044),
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
        frame_station(
            scene, (5.52, 3.44, 1.27 if self.high else 1.46), (0, -0.496, 0.802), 76
        )


class TBar(Station):
    def configure(self):
        self.supported = self.layout == "prone"
        self.pitch = 54 if self.supported else 61
        self.floor = 0.138
        self.foot_floor = dict.fromkeys(self.fixed, self.floor)
        self.span = 0.294 if self.supported else 0.173
        self.pelvis = Vector((0, 0.164, 0.943 if self.supported else 0.97))

    def place(self, u):
        self.p.set_pelvis(self.pelvis, pitch_deg=self.pitch)
        self.p.set_spine(flex_x_deg=0, head_pitch_deg=-13)
        for side, s in SIDES:
            self.p.set_clavicle(side, -2, 9 - 13 * u)
        self.feet(
            {side: Vector((0.184 * s, 0, 0.067 + self.floor)) for side, s in SIDES}, {}
        )
        update()

    def support(self):
        import numpy as np
        from freebody import rot

        skin = patch(self, "trunk") - np.array(self.pelvis)
        f = rot(self.pitch)
        down = f @ unit(0, -1, 0)
        along = f @ unit(0, 0, 1)
        coords = skin @ np.array(along)
        dist = skin[
            (coords > 0.199) & (coords < 0.401) & (abs(skin[:, 0]) < 0.093)
        ] @ np.array(down)
        pad = self.pelvis + along * 0.3 + down * (float(dist.max()) + 0.033)
        pf = self.pf
        self.chest_pad = pf.pad(
            "Sternum rest", (0.184, 0.068, 0.202), pad, (self.pitch, 0, 0)
        )
        base = pad + down * 0.042
        for s in (-1, 1):
            arm = (0.063 * s, base.y, base.z)
            pf.place_frame_bar("Saddle", base, arm, 0.015, "frame")
            pf.place_frame_bar(
                "Saddle riser", arm, (0.058 * s, -0.098, 0.033), 0.014, "frame"
            )

    def construct(self):
        pf = self.pf
        a = Vector((0, -0.363, 0.59 if self.supported else 0.567))
        b = Vector((0, -0.231, 0.89 if self.supported else 0.832))
        pivot, theta = side_arc(a, b, -1.281)
        r = self.rocker("central", pivot, theta)
        self.hub(pivot)
        pf.box("Hinge pedestal", (0.066, 0.076, pivot.z), (0, pivot.y, pivot.z * 0.5))
        pf.box("Base", (0.116, 1.774, 0.054), (0, 0.104, 0.029))
        pf.box("Pivot foot", (0.583, 0.089, 0.058), (0, pivot.y, 0.029))
        if self.supported:
            self.support()
        cross = a - pivot - Vector((0, 0, 0.233))
        tip = cross + Vector((0, -0.329, 0))
        self.link(r, (0, 0, 0), cross, 0.037)
        self.link(r, cross, tip, 0.035)
        for side, s in SIDES:
            center = Vector((s * self.span, a.y, a.z))
            self.extra_contacts["step." + side] = (
                "foot." + side,
                pf.box(
                    "Foot tread",
                    (0.213, 0.372, 0.04),
                    (0.19 * s, -0.045, 0.118),
                    mat="rubber",
                ),
            )
            for y in (0.089, -0.177):
                pf.box("Crossmember", (0.284, 0.064, 0.084), (0.145 * s, y, 0.063))
            swivel = not self.supported
            grip = self.handle(
                r, side, s, center, unit(0, -1, 0) if swivel else unit(1, 0, 0), swivel
            )
            corner = Vector((grip.x, cross.y, cross.z))
            self.link(r, corner, grip, 0.019, "steel")
            self.link(r, cross, corner)
            r.plate(tip, s, 0.14)

    def pole(self, s, u):
        return unit((0.777 if self.supported else 0.425) * s, 1, 0.142)

    def camera(self, scene):
        frame_station(scene, (4.399, 3.191, 2.211), (0, 0, 0.691), 71)
