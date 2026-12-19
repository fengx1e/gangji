"""An open cage, pedal-driven fan, chaincase and elbow linkages for the air bike."""
from math import sin, cos, degrees, radians, acos, atan2, hypot

from assemblies import line
from freebody import rot
from mathutils import Vector
from rigging import SIDES
from series_rig import X, Z


def install(Bike):
    import series_cardio

    setup, motion = Bike.configure, Bike.place

    def build(self):
        pf = self.pf

        def fan(factory, y, z, r, w):
            middle = Vector((0, y, z))
            self.rotor = self.move(pf.empty("Fan", middle))
            self.rotor.rotation_mode = "QUATERNION"
            pf.cyl("Fan centre", 0.074, 0.131, middle, (0, 90, 0), "frame_mid", segs=32)
            pf.cyl("Fan axle", 0.037, 0.371, middle, (0, 90, 0), "steel")
            for i in range(9):
                d = 360 * i / 9
                pf.box("Vane", (0.084, 0.035, r * 0.733), rot(d) @ (Z * r * 0.529),
                       (d, 0, 17), "frame_mid", 0.009, parent=self.rotor)
            for _, s in SIDES:
                axis = middle + X * (s * 0.069)
                pf.cyl("Fan bearing", 0.051, 0.022, axis, (0, 90, 0), "accent")
                points = [axis + rot(360 * i / 28) @ (Z * r) for i in range(28)]
                for n, top in enumerate(points):
                    pf.place_frame_bar("Guard rim", points[n-1], top, 0.013, "frame")
                    if n % 4 == 0:
                        pf.place_frame_bar("Guard strut", axis + s * 0.014 * X, top, 0.006, "steel")
                        if s > 0:
                            pf.place_frame_bar("Guard tie", top, top - 0.138 * X, 0.007, "frame")

        hub = series_cardio.hub
        series_cardio.hub = fan
        try:
            setup(self)
        finally:
            series_cardio.hub = hub
        self.lever_angles = {}
        self.connectors = {k: self.rod("Link rod", 0.011, "steel") for k, _ in SIDES}
        self.bell_cranks = {k: self.rod("Lever tail", 0.018, "frame") for k, _ in SIDES}
        for _, s in SIDES:
            pf.cyl("Crank eccentric", 0.062, 0.017,
                   self.crank + s * 0.066 * X, (0, 90, 0), "frame_mid")
            pf.place_frame_bar("Belt housing", self.crank + s * 0.041 * X,
                               (s * 0.043, -0.575, 0.375), 0.031, "frame_mid")
        pf.place_frame_bar("Meter neck", (0, -0.541, 0.776), (0, -0.651, 1.192), 0.025)
        series_cardio.console(pf, -0.651, 1.187, 0.199)
        pf.cyl("Seat adjuster", 0.018, 0.116,
               self.crank.lerp(self.saddle, 0.624), (0, 90, 0), "accent")

    def place(self, u):
        motion(self, u)
        self.rotor.rotation_quaternion = rot(degrees(self.phase)).to_quaternion()
        for k, s in SIDES:
            pivot = Vector((s * 0.176, -0.566, 0.387))
            # A small eccentric on the main axle drives the hand lever. Solve
            # the triangle from the crank rather than stretching the link rod.
            pedal = self.crank + Vector((s * 0.074, s * 0.0135 * sin(self.phase), -s * 0.0135 * cos(self.phase)))
            offset = pedal - pivot
            radius = 0.18
            y = self.crank.y - pivot.y - radius * sin(radians(-8.8))
            z = self.crank.z - pivot.z + radius * cos(radians(-8.8))
            length = hypot(y, z)
            span = hypot(offset.y, offset.z)
            a = atan2(offset.z, offset.y) - acos((span**2 + radius**2 - length**2) / (2 * span * radius))
            self.lever_angles[k] = 90 + degrees(a)
            tip = pivot + rot(self.lever_angles[k]) @ Vector((-s * 0.071, 0, -radius))
            if abs((tip - pedal).length - hypot(length, 0.031)) > 1e-5:
                raise ValueError("Variable hand-lever rod length")
            line(self.bell_cranks[k], pivot, tip)
            line(self.connectors[k], tip, pedal)

    Bike.configure = build
    Bike.place = place
