"""Cable curl trajectories with preacher or inner-thigh support."""

from math import cos, pi, radians, sin

import numpy as np
from batch_templates import unit
from freebody import rot
from mathutils import Vector
from pulley_body import PulleyBody
from rigging import SIDES, grip_axis, palm_rotation, solve
from studio import frame_camera, update
from upper import lean
from variants import patch


class CableCurl(PulleyBody):
    def config(self):
        self.variant = self.params.get("upper_variant")
        self.preach = self.variant == "preacher"
        self.inside = self.variant == "concentration"
        self.high = self.params["arm_setup"] == "overhead"
        self.back = self.variant == "bayesian"
        self.cord = self.attach == "rope"
        self.preload = any("悬空" in step for step in self.ex.steps)
        if self.cord or any("1秒" in step for step in self.ex.steps):
            self.balanced = tuple(
                0.5 - 0.5 * cos(pi * max(0, min((f - 1) / 23, 1, (89 - f) / 36)))
                for f in range(1, 91)
            )
            self.poses = (1, 13, 35)
        if self.attach == "straight_bar":
            self.half = 0.223
        if self.inside:
            self.ankles = {
                side: Vector((s * 0.392, -0.463, 0.067)) for side, s in SIDES
            }
            self.skin_patches = ("leg.L",)
        elif self.high:
            self.ankles = {side: Vector((s * 0.186, -0.37, 0.067)) for side, s in SIDES}
        if self.back:
            self.ankles["R"].y = -0.266
            self.ankles["L"].y = 0.116

    def place(self, u):
        if self.inside or self.high:
            self.p.set_pelvis((0, 0.10, 0.535), pitch_deg=37 if self.inside else 2)
            self.p.set_spine(
                flex_x_deg=23.24 if self.inside else 0,
                head_pitch_deg=-9 if self.inside else 0,
            )
        elif self.preach:
            self.p.set_pelvis((0, 0, 0.853), pitch_deg=18)
        else:
            self.p.set_pelvis(
                (0, 0.03, 0.817 if self.back else 0.86),
                pitch_deg=13 if self.back else 0,
            )
        self.feet(self.ankles, {}, 0.53 if self.inside else 0.137)

    def construct(self):
        if self.inside or self.high:
            self.seat_at(
                (0, 0.082, float(patch(self, "trunk")[:, 2].min()) - 0.0004),
                (0.354, 0.38),
            )
        if self.preach:
            a = unit(0.21, -1, -1)
            b = lean(-58)
            sh = self.joint("upperarm01", "L")
            elbow = sh + a * self.p.upper_arm_len
            solve(
                self.p,
                "L",
                elbow + b * self.p.lower_arm_len,
                palm_rotation(self.rig, "L", grip_axis(b, "supinated", 1), b, 1),
                a,
            )
            update()
            n = rot(45) @ unit(0, 0, 1)
            pos = sh * 0.36 + elbow * 0.64
            pos += n * (
                float(((patch(self, "upper.L") - np.array(pos)) @ np.array(n)).min())
                - 0.026
            )
            pos += Vector((0.051, -0.046, -0.016))
            pad = self.pf.pad(
                "Preacher support", (0.144, 0.174, 0.052), pos, (45, 0, 0)
            )
            self.extra_contacts["upper arm / preacher"] = ("upper.L", pad)
            base = pos - n * 0.056
            self.pf.box(
                "Pad post", (0.053, 0.052, base.z), (base.x + 0.019, base.y, base.z / 2)
            )
            self.pf.box(
                "Pad foot",
                (0.159, 0.25, 0.044),
                (base.x + 0.044, base.y - 0.096, 0.022),
            )
        super().construct()
        if self.preload:
            self.runs["L"].suspension = 0.041

    def outlet(self, side):
        if self.high:
            s = 1 if side == "L" else -1
            return (s * 1.014, -0.066, 1.577), (s, 0, 0)
        if self.back:
            return (0.512, 0.455, 0.139), (0, 1, 0)
        x = 0.083 if self.inside else 0.241 if self.one else 0
        return (x, -1.134 if self.preach else -0.978, 0.143), (0, -1, 0)

    def path(self, side, s, u):
        axis = None
        if self.high:
            a = unit(s, -0.186, 0.193)
            ang = radians(24 + 104 * u)
            b = unit(s * cos(ang), -0.174, sin(ang))
            axis = unit(0, -s, 0)
        elif self.preach:
            a, b = unit(s * 0.21, -1, -1), lean(-58 - 96 * u)
        elif self.inside:
            a = unit(s * 0.126, -0.058 - 0.047 * u, -1)
            b = (lean(-49 - 68 * u) + Vector((-s * 0.372, 0, 0))).normalized()
        elif self.back:
            a = unit(s * 0.454, -0.095, -1)
            b = (
                lean(-11 - 108 * u) + Vector((s * (-0.045 + 0.382 * u), 0, 0))
            ).normalized()
        else:
            a = unit(s * 0.214, -0.143, -1)
            b = lean(-23 - (97 if self.grip == "supinated" else 111) * u)
            if self.half:
                x = (
                    s * self.half
                    - self.joint("upperarm01", side).x
                    - a.x * self.p.upper_arm_len
                ) / self.p.lower_arm_len
                b = b * (1 - x * x) ** 0.5 + Vector((x, 0, 0))
                axis = unit(-s if self.grip == "supinated" else s, 0, 0)
            elif self.cord:
                b = (
                    lean(-29 - 93 * u) + Vector((-s * (0.489 - 0.254 * u**3), 0, 0))
                ).normalized()
            else:
                b = (b + Vector((-s * 0.108, 0, 0))).normalized()
        return self.segments(side, s, a, b, axis)

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        if self.inside:
            joint = self.joint("lowerarm01", "L")
            pts = p[ids["upper.L"]]
            distal = pts[np.linalg.norm(pts - np.array(joint), axis=1) < 0.077]
            contact["elbow / inner thigh"] = 1000 * min(
                patches["leg.L"].bvh.find_nearest(v)[3] for v in distal
            )
            for part in ["fore.L", "upper.L", "hand.L"]:
                pen[part + " / thigh"] = 1000 * patches[part].overlap(patches["leg.L"])

    def camera(self, scene):
        if self.preload:
            return frame_camera(
                scene, (6.14, 1.993, 1.40), (0, -0.519, 0.86), 4.336, 68
            )
        if self.high:
            return frame_camera(scene, (0.64, -6.82, 1.64), (0, 0.04, 0.835), 6.1, 67)
        if self.inside:
            return frame_camera(
                scene, (-5.26, -3.66, 1.74), (0, -0.366, 0.863), 4.47, 68
            )
        if self.back:
            return frame_camera(
                scene, (5.52, -2.133, 1.395), (0, 0.271, 0.883), 4.24, 68
            )
        frame_camera(scene, (5.23, -2.53, 1.41), (0, -0.48, 0.88), 4.75, 68)
