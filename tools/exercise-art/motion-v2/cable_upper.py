"""Shoulder-height fly/row variations, elbow-led upright pulls and wrist flexion."""

from math import cos, pi, radians, sin

from batch_templates import unit
from mathutils import Vector
from pulley_body import PulleyBody
from studio import frame_camera, update
from upper import lean


class HighElbow(PulleyBody):
    def config(self):
        self.rear = self.ex.motion == "反向飞鸟"
        self.wrist = self.ex.motion == "腕部屈伸"
        if self.attach == "straight_bar":
            self.half = 0.223 if self.wrist else 0.266
        if self.attach == "rope":
            self.rope_side = -1
            self.rope_length = 0.229
        if any("1秒" in step for step in self.ex.steps):
            self.balanced = tuple(
                0.5 - 0.5 * cos(pi * max(0, min((f - 1) / 24, 1, (89 - f) / 34)))
                for f in range(1, 91)
            )
            self.poses = (1, 13, 38)

    def construct(self):
        super().construct()
        if self.half and not self.wrist:
            self.runs["L"].suspension = 0.044

    def outlet(self, side):
        s = 1 if side == "L" else -1
        if self.rear:
            if self.one:
                return (0.224, -1.211, 1.269), (0, -1, 0)
            return (-s * 0.957, -1.02, 1.289), (-s, 0, 0)
        return (0, -0.899 if self.wrist else -0.816, 0.11), (0, -1, 0)

    def place(self, u):
        self.p.set_pelvis((0, 0.022, 0.865))
        self.feet(self.ankles, {})
        for side, s in self.hands:
            if self.rear:
                self.p.set_clavicle(side, 1, 18 - 25 * u)
            elif not self.wrist:
                self.p.set_clavicle(side, 10 * u, 5)
        update()

    def path(self, side, s, u):
        sh = self.joint("upperarm01", side)
        if self.rear:
            if self.one:
                a = radians(5 + 101 * u)
                return self.segments(
                    side,
                    s,
                    unit(s * sin(a), -cos(a), -0.13 + 0.146 * u),
                    unit(-s * (0.107 + 0.49 * u), -1, -0.114 * u),
                    unit(s, -0.301, -0.116),
                )
            angle = radians(-24 + 124 * u)
            a = unit(s * sin(angle), -cos(angle), (0.187 * s - 0.032) * (1 - u))
            b = unit(
                s * sin(angle - 0.27), -cos(angle - 0.27), (0.227 * s - 0.022) * (1 - u)
            )
            return self.segments(side, s, a, b, unit(0, 0, -1))
        if self.wrist:
            wrist = Vector((s * self.half, sh.y - 0.125, sh.z - 0.459))
            return self.hand_pose(
                side, s, wrist, unit(s, 0.678, -0.41), lean(6 - 67 * u), unit(-s, 0, 0)
            )
        z = -0.448 + (0.451 if self.half else 0.353) * u
        x = self.half if self.half else 0.131 + 0.071 * u
        wrist = Vector((s * x, sh.y - 0.135 - (0.051) * u, z + sh.z))
        axis = unit(s, 0, 0) if self.half else unit(s, 0.35, 0.173)
        return self.hand_pose(
            side, s, wrist, unit(s, -0.069, 0.827 * u), lean(-24 - 17 * u), axis
        )

    def camera(self, scene):
        if self.rear and not self.one:
            frame_camera(scene, (0.32, 6.144, 1.958), (0, -0.613, 0.849), 6.342, 71)
        elif self.rear:
            frame_camera(scene, (4.68, 2.371, 1.48), (0.075, -0.551, 0.886), 4.742, 69)
        elif self.wrist:
            frame_camera(scene, (5.531, -1.819, 1.027), (0, -0.527, 0.853), 4.644, 70)
        else:
            frame_camera(scene, (4.059, -3.747, 1.173), (0, -0.479, 0.884), 4.945, 67)


class OneSide(PulleyBody):
    def config(self):
        self.rotator = self.ex.motion == "肩袖旋转"
        if self.rotator:
            self.balanced = tuple(
                0.5 - 0.5 * cos(pi * max(0, min((f - 1) / 23, 1, (89 - f) / 34)))
                for f in range(1, 91)
            )
            self.poses = (1, 13, 39)
        self.skin_patches = ("leg.L", "leg.R")

    def outlet(self, side):
        if self.rotator:
            return (-0.728, -0.445, 1.056), (-1, 0, 0)
        return (0.798, -0.129, 0.131), (1, 0, 0)

    def place(self, u):
        self.p.set_pelvis((0, 0.017, 0.86))
        self.feet(self.ankles, {})
        if not self.rotator:
            self.p.set_spine(side_y_deg=28 * u)
        update()

    def path(self, side, s, u):
        if self.rotator:
            ang = radians(-41 + 98 * u)
            a = unit(-0.094, -0.152, -1)
            b = unit(sin(ang), -cos(ang), -0.094 * sin(ang) + 0.152 * cos(ang))
            return self.segments(side, s, a, b, unit(0, 0, -1))
        a = unit(0.241 + 0.724 * u, -0.103, -1)
        b = unit(0.177 + 0.512 * u, -0.361, -1)
        return self.segments(side, s, a, b, unit(0, 1, 0))

    def free_arm(self, u):
        if self.rotator:
            self.loose("R", -1, "sides")
        else:
            self.palm(
                "R",
                self.joint("upperleg01", "R")
                + Vector((-0.076 - 0.011 * u, -0.003, 0.137)),
                unit(-0.8, 1, 0),
                unit(0.29, -0.76, -1),
                unit(1, 0.24, 0),
            )

    def correct_fold(self, body, pose, u, delta):
        if not self.rotator:
            return
        from cable_fold import arm_rest

        arm_rest(self, body, pose, delta)

    def measure(self, u, p, ids, patches, pen, contact):
        import numpy as np

        super().measure(u, p, ids, patches, pen, contact)
        if self.rotator:
            e = np.array(self.joint("lowerarm01", "L"))
            pts = p[ids["upper.L"]]
            pts = pts[np.linalg.norm(pts - e, axis=1) < 0.073]
        else:
            pts = p[ids["hand.R"]]
            pen["supporting palm"] = 1000 * patches["hand.R"].overlap(patches["trunk"])
        contact["elbow / ribs" if self.rotator else "hand / hip"] = 1000 * min(
            patches["trunk"].bvh.find_nearest(v)[3] for v in pts
        )

    def camera(self, scene):
        if self.rotator:
            frame_camera(
                scene, (1.46, -5.622, 3.233), (-0.244, -0.167, 0.864), 5.019, 67
            )
        else:
            frame_camera(
                scene, (1.052, -5.733, 1.438), (0.347, -0.092, 0.893), 4.689, 69
            )
