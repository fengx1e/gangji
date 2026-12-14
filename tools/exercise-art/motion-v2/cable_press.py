"""Free-moving handles flanking a fitted incline or flat bench."""

from math import cos, radians, sin

from batch_templates import UpperDumbbells, unit
from mathutils import Vector
from pulley_body import PulleyBody
from rigging import SIDES
from studio import frame_camera


class Lying(PulleyBody):
    back_panel = UpperDumbbells.back_panel
    trunk_geometry = UpperDumbbells.trunk_geometry
    calibrate_feet = UpperDumbbells.calibrate_feet
    put_legs = UpperDumbbells.put_legs
    place = UpperDumbbells.place

    def config(self):
        self.action = self.ex.motion
        self.fly = self.action == "夹胸/飞鸟"
        self.support = "bench_back"
        self.posture = "supine"
        self.floor_back = False
        self.angle = (self.params.get("bench_angle_deg") or 0) - 90
        self.base_xyz = (0, 0.04, 0.559)
        self.ankles = {side: Vector((s * 0.175, -0.46, 0.067)) for side, s in SIDES}
        UpperDumbbells.lie(self, 0.425)

    def outlet(self, side):
        s = 1 if side == "L" else -1
        return (s * 0.958, 0.687, 0.142), (s, 0, 0)

    def path(self, side, s, u):
        if self.fly:
            a = radians(1 + 97 * u)
            b = a + 0.372
            return self.segments(
                side,
                s,
                unit(s * cos(a), -0.235, sin(a)),
                unit(s * cos(b), -0.038, sin(b)),
                unit(0, -1, 0),
            )
        a = unit(s * 0.84, -0.49, -0.20).lerp(unit(s * 0.096, -0.123, 0.955), u)
        b = unit(-s * (0.11 + 0.186 * u), 0.03, 1)
        return self.segments(side, s, a, b, unit(s, -0.376, 0.12))

    def camera(self, scene):
        frame_camera(scene, (2.84, -5.54, 3.114), (0, 0.301, 0.829), 6.254, 67)
