"""Belt squat with an under-deck return and a loaded vertical trolley."""

from math import cos, degrees, pi, sin

import numpy as np
from cable_rig import Run
from freebody import rot
from lower_station import Lower
from mathutils import Vector
from rack_belt import hips
from rigging import SIDES
from sled_frame import PlateLift
from studio import update


class Belt(Lower):
    def init_pose(self):
        self.level = 0.232
        self.fixed = dict.fromkeys(self.fixed, True)
        self.foot_floor = dict.fromkeys(self.fixed, self.level)
        self.ankles = {
            k: Vector((s * 0.191, -0.046, self.level + 0.067)) for k, s in SIDES
        }
        self.eye = (5.4, -2.51, 1.361)
        self.focus = (0, -0.242, 0.91)
        self.skin_patches = ("leg.L", "leg.R")

    def place(self, u):
        self.pitch = 5 + 10 * u
        self.p.set_pelvis(
            (0, 0.011 + 0.175 * u, self.level + 0.866 - 0.405 * u), pitch_deg=self.pitch
        )
        self.p.set_spine(head_pitch_deg=-0.62 * self.pitch)
        self.feet(self.ankles, {}, 0.40, 0.316)
        update()

    def construct(self):
        pf = self.pf
        self.strap = pf.empty("Belt")
        self.strap.rotation_mode = "QUATERNION"
        self.locate(0, {})
        waist = (self.skin("trunk") - np.array(hips(self))) @ np.array(rot(self.pitch))
        h = 0.139
        rows = waist[abs(waist[:, 2] - h) < 0.028, :2]
        theta = [i * pi / 12 - pi / 2 for i in range(24)]
        norm = np.array([(cos(a), sin(a)) for a in theta])
        extent = (rows @ norm.T).max(axis=0) + 0.0078
        hull = [
            np.linalg.solve(norm[[i - 1, i]], extent[[i - 1, i]])
            for i in range(len(theta))
        ]
        for i, a in enumerate(theta):
            b, c = hull[i], hull[(i + 1) % len(theta)]
            local = (*(b + c) * 0.5, h)
            patch = pf.box(
                "Load belt",
                (0.012, float(np.linalg.norm(b - c)) + 0.003, 0.047),
                local,
                (0, 0, degrees(a)),
                mat="pad",
                bevel=0.002,
                parent=self.strap,
            )
            if i in (6, 18):
                self.extra_contacts["belt." + ("L" if i == 6 else "R")] = (
                    "trunk",
                    patch,
                )
        tip = Vector((0, -extent[0] - 0.033, h))
        pf.box(
            "Front clasp",
            (0.087, 0.037, 0.051),
            tip,
            (0, 0, 0),
            mat="frame_mid",
            parent=self.strap,
        )
        pf.cyl("Clip", 0.017, 0.079, tip, (0, 90, 0), mat="steel", parent=self.strap)
        self.ring = pf.empty("Hip eye", tip, parent=self.strap)
        self.local = tip
        for side, s in SIDES:
            x = s * 0.255
            pf.box(
                "Deck",
                (0.412, 0.881, 0.059),
                (x, -0.064, self.level - 0.0295),
                mat="frame_mid",
            )
            for y in (-0.414, 0.278):
                pf.box(
                    "Stand",
                    (0.072, 0.072, self.level),
                    (s * 0.385, y, self.level * 0.5),
                )
                if s > 0:
                    pf.box("Foot", (0.826, 0.078, 0.061), (0, y, 0.031))
            self.rail(
                side,
                (s * 0.273, -0.472, self.level + 1.06),
                (0, 0, -1),
                (-s * 0.141, -1, 0),
                (s * 0.46, 0.28, -1),
                0.233,
            )
            pf.place_frame_bar(
                "Grip post",
                (s * 0.273, -0.472, self.level + 0.959),
                (s * 0.273, -0.472, 0.163),
                0.024,
            )
            pf.box("Cross foot", (0.071, 1.44, 0.054), (s * 0.292, -0.389, 0.029))
        low = Vector((0, -0.19, 0.162))
        outlet = Vector((0, -0.908, 0.162))
        pf.cyl("Floor pulley", 0.051, 0.046, low, (0, 90, 0), "rubber")
        pf.cyl("Guide shaft", 0.013, 0.262, low, (0, 90, 0))
        pf.place_frame_bar("Return cable", low, outlet, 0.005, "steel")
        pf.box("Lift base", (0.827, 0.082, 0.075), (0, -1.072, 0.038))
        ctor = PlateLift if self.plate else Run
        line = ctor(pf, outlet, (0, -1, 0), "Belt squat lift", self.ring, 1.569)
        line.anchor = low
        self.runs["central"] = line

    def locate(self, u, paths):
        self.strap.location = hips(self)
        self.strap.rotation_quaternion = rot(self.pitch).to_quaternion()
        return [self.strap]

    def correct_fold(self, body, pose, u, delta):
        super().correct_fold(body, pose, u, delta)
        from sled_fold import hip_crease

        hip_crease(self, body, pose, delta)

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        for side, _ in SIDES:
            pen["thigh / forearm." + side] = 1000 * patches["leg." + side].overlap(
                patches["fore." + side]
            )

    def sync_errors(self):
        errors = super().sync_errors()
        target = hips(self) + rot(5 + 10 * self.stroke) @ self.local
        errors["harness"] = 1000 * (target - self.ring.matrix_world.translation).length
        return errors
