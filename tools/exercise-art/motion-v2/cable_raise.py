"""Deltoid and scapular arcs with crossed or low attachments."""

from math import cos, pi, radians, sin

from batch_templates import unit
from mathutils import Vector
from pulley_body import PulleyBody
from rigging import SIDES
from studio import frame_camera, update
from upper import lean


class Shoulder(PulleyBody):
    def config(self):
        self.press = self.ex.motion == "过头推举"
        self.shrug = self.ex.motion == "耸肩"
        self.front = self.params["arm_path"] == "anterior_lift"
        self.tilt = "press_to_tilt" in self.params.get("modifiers", [])
        self.cross = self.params["arm_path"] == "scapular_lift"
        self.horizontal = self.params["pulley_position"] == "chest"
        if self.attach == "straight_bar":
            self.half = 0.22
        if self.attach == "rope":
            self.rope_length = 0.208
            self.rope_side = -1
        if self.front:
            self.ankles = {
                side: Vector((s * 0.227, -0.036, 0.067)) for side, s in SIDES
            }
        if any("1秒" in st for st in self.ex.steps):
            self.balanced = tuple(
                0.5 - 0.5 * cos(pi * max(0, min((f - 1) / 23, 1, (89 - f) / 36)))
                for f in range(1, 91)
            )
            self.poses = (1, 13, 39)

    def place(self, u):
        if self.tilt:
            self.p.set_pelvis((0.1, 0.026, 0.836), roll_deg=12)
        else:
            self.p.set_pelvis((0, 0.038, 0.852), pitch_deg=7 if self.cross else 0)
        self.feet(self.ankles, {}, 0.14)
        for side, s in self.hands:
            if self.shrug:
                self.p.set_clavicle(side, -8 + 36 * u, 4 - 13 * u)
            elif self.cross:
                self.p.set_clavicle(side, -3 + 7 * u, 33 * (1 - u) ** 2)
            else:
                self.p.set_clavicle(side, 1 + 7 * u, 2)
        update()

    def construct(self):
        super().construct()
        if self.tilt:
            self.post_grip("R", (-0.493, -0.124, 1.166), (-0.804, -0.113))

    def free_arm(self, u):
        if self.tilt:
            self.brace_post()
        elif self.horizontal:
            self.palm(
                "R",
                (-0.1808, 0.048, 1.018),
                unit(-1, 0.29, 0.01),
                unit(0.24, -0.86, -0.56),
                unit(1, 0.16, 0.12),
                True,
            )
        else:
            super().free_arm(u)

    def outlet(self, side):
        s = 1 if side == "L" else -1
        if self.front:
            return (0, 0.277, 0.109), (0, 1, 0)
        if self.press or self.shrug:
            return (s * 0.829, 0.58 if self.press else 0.286, 0.138), (s, 0, 0)
        if self.cross:
            return (-s * 0.805, -0.852, 0.157), (-s, 0, 0)
        if self.tilt:
            return (-0.672, -0.287, 0.135), (-1, 0, 0)
        return (
            -0.79,
            -0.365 if self.horizontal else -0.562,
            1.14 if self.horizontal else 0.145,
        ), (-1, 0, 0)

    def path(self, side, s, u):
        if self.front:
            a = unit(s * 0.215, -sin(radians(12 + 76 * u)), -cos(radians(12 + 76 * u)))
            if self.half:
                x = (
                    s * self.half
                    - self.joint("upperarm01", side).x
                    - a.x * self.p.upper_arm_len
                ) / self.p.lower_arm_len
                b = lean(-22 - 73 * u) * (1 - x * x) ** 0.5 + Vector((x, 0, 0))
                return self.segments(side, s, a, b, unit(s, 0, 0))
            b = unit(-s * 0.413, -sin(radians(29 + 66 * u)), -cos(radians(29 + 66 * u)))
            return self.segments(side, s, a, b, unit(s, 0, 0))
        if self.press:
            a = unit(s * 0.83, -0.438, -0.494).lerp(unit(s * 0.188, -0.121, 1), u)
            b = unit(-s * (0.044 + 0.115 * u), -0.022, 1)
            return self.segments(side, s, a, b, unit(s, -0.445, 0.078))
        if self.shrug:
            return self.segments(
                side, s, unit(s * 0.713, 0.005, -1), unit(s * 0.452, -0.192, -1)
            )
        if self.cross:
            az = radians(-26 + 179 * u)
            a = unit(
                s * sin(az),
                -0.671 + 0.289 * u * u - (0.414 + s * 0.167) * (1 - u) ** 3,
                -cos(az),
            )
            b = unit(
                s * sin(az - 0.498 + 0.223 * u),
                -0.832 + 0.315 * u * u - s * 0.488 * (1 - u) ** 3,
                -cos(az - 0.498 + 0.223 * u),
            )
            return self.segments(side, s, a, b, unit(s * cos(az), -0.051, sin(az)))
        if self.horizontal:
            theta = radians(-19 + 101 * u)
            a = unit(sin(theta), -cos(theta), -0.184)
            b = unit(sin(theta - 0.548), -cos(theta - 0.548), -0.16)
            return self.segments(side, s, a, b, unit(0, 0, -1))
        angle = radians((13 if self.tilt else 9) + (82 if self.tilt else 86) * u)
        a = unit(sin(angle), -0.26, -cos(angle))
        b = unit(sin(angle - 0.27), -0.461, -cos(angle - 0.27))
        return self.segments(side, s, a, b, unit(0 if self.tilt else -0.346, 1, 0))

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        if self.one and self.horizontal:
            contact["hand / waist.R"] = 1000 * min(
                patches["trunk"].bvh.find_nearest(v)[3] for v in p[ids["hand.R"]][::12]
            )
        if self.cross:
            for a, b in (
                ("fore.L", "fore.R"),
                ("hand.L", "fore.R"),
                ("hand.R", "fore.L"),
            ):
                pen[a + " / " + b] = 1000 * patches[a].overlap(patches[b])

    def camera(self, scene):
        if self.front:
            frame_camera(scene, (5.711, -2.016, 1.019), (0, 0.164, 0.878), 4.108, 67)
        elif self.cross:
            frame_camera(scene, (0.853, -6.44, 1.47), (0, -0.378, 0.854), 6.258, 67)
        elif self.shrug:
            frame_camera(scene, (1.292, 6.66, 1.391), (0, 0.174, 0.851), 5.628, 67)
        elif self.press:
            frame_camera(scene, (1.375, -6.24, 1.61), (0, 0.126, 0.936), 5.32, 67)
        else:
            frame_camera(
                scene,
                (1.88, -6.224, 1.626),
                (-0.12 if self.tilt else -0.237, -0.184, 0.876),
                4.797,
                67,
            )
