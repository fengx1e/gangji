"""Fixed-radius presses. Independent effort and a separate seat grip for one side."""

from bar_power import window
from batch_templates import UpperDumbbells, unit
from lever_frame import Station, frame_station, side_arc
from mathutils import Vector
from rigging import SIDES
from studio import update


class Press(Station):
    trunk_geometry = UpperDumbbells.trunk_geometry
    calibrate_feet = UpperDumbbells.calibrate_feet
    put_legs = UpperDumbbells.put_legs

    def configure(self):
        self.action = self.ex.motion
        self.posture = self.params["body_setup"]
        self.flat = self.posture == "supine"
        self.dip = self.action == "臂屈伸（双杠/凳）"
        self.up = self.action == "过头推举"
        self.neutral = self.grip == "neutral"
        if any("停1秒" in t for t in self.ex.steps):
            self.balanced = tuple(window(i, 0, 24, 54, 88) for i in range(90))
            self.poses = (1, 13, 38)
        if self.flat:
            self.support = "bench_back"
            self.floor_back = False
            self.angle = -90
            self.base_xyz = (0, 0.04, 0.559)
            self.ankles = {side: Vector((s * 0.175, -0.46, 0.067)) for side, s in SIDES}
            UpperDumbbells.lie(self, 0.425)

    def place(self, u):
        if self.flat:
            UpperDumbbells.place(self, u)
        else:
            self.sit(
                u,
                lift=(2 + 11 * u if self.up else -1),
                forward=-3 + (5 if self.dip or self.up else 7) * u,
            )
        update()

    def travel(self):
        if self.flat:
            return (0.294, 0.315, 0.814, 0.424, 1.076, -0.627)
        if self.up:
            if self.plate and not self.neutral:
                return (0.306, -0.235, 0.988, -0.137, 1.545, -0.61)
            return (0.306, -0.218, 1.056, -0.119, 1.546, -0.61)
        if self.dip:
            return (0.29, -0.186, 0.814, -0.122, 0.411, -0.704)
        if self.layout == "decline":
            return (0.302, -0.26, 0.839, -0.542, 0.672, 0.524)
        if self.layout == "incline":
            return (0.307, -0.256, 0.927, -0.569, 1.196, 0.592)
        if self.neutral:
            return (0.253, -0.243, 0.868, -0.633, 0.925, 0.562)
        return (0.312, -0.238, 0.86, -0.622, 0.925, 0.57)

    def construct(self):
        pf = self.pf
        if not self.flat:
            self.rest(skin=self.cushion(), length=0.34, width=0.244, z=0.819)
        span, y, z, top_y, top_z, offset = self.travel()
        for side, s in SIDES:
            a = Vector((s * span, y, z))
            b = Vector((s * span, top_y, top_z))
            pivot, theta = side_arc(a, b, offset)
            x = s * (0.526 if self.up or self.flat else 0.494)
            pivot.x = x
            r = self.rocker(side, pivot, theta)
            self.hub(pivot)
            self.stand(s, pivot)
            axis = (
                unit(0, 1, 0)
                if self.dip
                else unit(0, -1, 0)
                if self.up and self.neutral
                else unit(0, 0, -1)
                if self.neutral
                else unit(1, 0, 0)
            )
            point = self.handle(r, side, s, a, axis, self.neutral)
            tip = Vector((0, point.y, point.z))
            self.link(r, (0, 0, 0), tip, 0.031)
            self.link(r, tip, point, 0.016, "steel")
            pf.cyl(
                "Grip socket", 0.037, 0.058, tip, (0, 90, 0), "frame_mid", parent=r.root
            )
            if self.flat or self.up:
                self.effort(
                    side,
                    s,
                    (0, -0.409, -0.184),
                    (0, -0.387, -0.207),
                    (x, 0.394, 0.264),
                    (0, 1, 0),
                    0.145,
                    1.523,
                )
            elif self.dip:
                self.effort(
                    side,
                    s,
                    (0, -0.354, -0.098),
                    (0, 0.211, 0.196),
                    (x, -1.029, 1.21),
                    (0, -1, 0),
                    0.144,
                    1.435,
                )
            else:
                self.effort(
                    side,
                    s,
                    (0, 0.432, 0.036),
                    (0, 0.298, 0.025),
                    (x, 0.414, 0.172),
                    (0, 1, 0),
                    0.142,
                    1.48,
                )
        if self.one:
            self.seat_handle()

    def stand(self, s, c):
        pf = self.pf
        x = c.x + s * 0.065
        pf.box("Machine stand", (0.069, 0.082, c.z), (x, c.y, c.z * 0.5))
        lo = min(-1.37 if self.dip and not self.plate else -0.741, c.y - 0.145)
        hi = max(0.778 if not self.plate and not self.dip else 0.25, c.y + 0.109)
        pf.box("Foot rail", (0.095, hi - lo, 0.051), (x, (hi + lo) * 0.5, 0.026))
        if s > 0:
            pf.box("Base tie", (x * 2 + 0.094, 0.075, 0.049), (0, 0.103, 0.026))
            if self.up or self.flat:
                pf.box("Base tie", (x * 2 + 0.094, 0.075, 0.052), (0, c.y, 0.03))
        delta = -0.276 if c.y > 0 else 0.274
        pf.place_frame_bar(
            "Corner brace",
            (x, c.y + delta, 0.034),
            (x, c.y, c.z * 0.623),
            0.026,
            "frame_mid",
        )

    def pole(self, s, u):
        if self.dip:
            return unit(0.403 * s, 1, 0.035)
        if self.up:
            return unit(0.855 * s, -0.302, -1.06)
        if self.flat:
            return unit(0.794 * s, -0.81, -0.592)
        return unit((0.492 if self.neutral else 0.96) * s, 0.375, -1)

    def free_arm(self, u):
        self.brace_post()

    def camera(self, scene):
        angle = (4.641, -5.16, 3.74) if self.flat else (4.413, -5.24, 1.812)
        if self.layout in ("incline", "decline"):
            angle = (3.21, -5.792, 1.207)
        if self.layout == "incline":
            angle = (-4.582 if self.one else 4.582, -4.86, 1.31)
        if self.up:
            angle = (2.071, -6.275, 1.853)
        if self.dip:
            angle = (5.465, 2.221, 1.17)
        frame_station(scene, angle, (0, 0, 0.794), 75)
