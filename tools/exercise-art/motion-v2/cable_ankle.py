"""Strapped ankle actions. The cuff follows the evaluated shin frame."""

from math import cos, degrees, pi, radians, sin

import numpy as np
from batch_templates import bent_leg, unit
from mathutils import Matrix, Vector
from pulley_body import PulleyBody
from qa_check import signed
from rigging import SIDES
from studio import frame_camera, update
from variants import patch


class Cuff(PulleyBody):
    def config(self):
        self.hands = ()
        self.fixed["L"] = False
        self.foot_floor["L"] = None

    def frame(self):
        a = self.joint("foot", "L")
        z = (self.joint("lowerleg01", "L") - a).normalized()
        x = unit(0, 1, 0).cross(z).normalized()
        return a + z * 0.069, Matrix((x, z.cross(x), z)).transposed()

    def construct(self):
        origin, turn = self.frame()
        root = self.pf.empty("Ankle strap")
        root.rotation_mode = "QUATERNION"
        self.sleeve = root
        self.pieces = []
        cloud = (
            np.concatenate([patch(self, "leg.L"), patch(self, "foot.L")])
            - np.array(origin)
        ) @ np.array(turn)
        band = cloud[
            (np.abs(cloud[:, 2]) < 0.031)
            & (np.linalg.norm(cloud[:, :2], axis=1) < 0.11)
        ]
        facing = self.clasp()
        for i in range(16):
            a = facing + 2 * pi * i / 16
            normal = unit(cos(a), sin(a), 0)
            h = float(np.max(band @ normal))
            self.pieces.append(
                self.pf.box(
                    "Ankle band",
                    (0.012, 0.028, 0.058),
                    normal * (h + 0.0088),
                    (0, 0, degrees(a)),
                    mat="rubber",
                    bevel=0.003,
                    parent=root,
                )
            )
            if i == 0:
                self.pf.box(
                    "D ring",
                    (0.021, 0.035, 0.029),
                    normal * (h + 0.019),
                    (0, 0, degrees(a)),
                    mat="steel",
                    parent=root,
                )
                eye = self.pf.empty("Ankle eye", normal * (h + 0.027), parent=root)
        self.connect("L", eye)
        self.rests()

    def locate(self, u, paths):
        center, turn = self.frame()
        self.sleeve.location = center
        self.sleeve.rotation_quaternion = turn.to_quaternion()
        return [self.sleeve]

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        skin = np.concatenate([p[ids["leg.L"]], p[ids["foot.L"]]])
        low = skin[
            np.linalg.norm(skin - np.array(self.sleeve.location), axis=1) < 0.115
        ]
        contact["ankle strap"] = (
            abs(min(float(signed(low, o).min()) for o in self.pieces)) * 1000
        )
        for a, b in [("leg.L", "leg.R"), ("foot.L", "leg.R"), ("foot.L", "foot.R")]:
            pen[a + " / " + b] = patches[a].overlap(patches[b]) * 1000


class StandingHip(Cuff):
    def config(self):
        super().config()
        self.inward = self.params["lower_variant"] == "adduction"
        self.front = "cable_in_front" in self.params.get("modifiers", [])
        self.mast = 1 if self.inward else -1
        self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")
        self.ankles["R"] = Vector((-0.126 if self.inward else -0.163, -0.024, 0.067))

    def clasp(self):
        return 0 if self.inward else pi + 0.13 if self.front else pi - 0.14

    def outlet(self, side):
        return (
            self.mast * 0.692,
            -0.304 if self.front or self.inward else 0.192,
            0.157,
        ), (self.mast, 0, 0)

    def rests(self):
        self.hold = "L" if self.inward else "R"
        pos = self.runs["L"].anchor
        self.post_grip(
            self.hold,
            (self.mast * 0.514 if self.inward else self.mast * 0.561, -0.155, 1.109),
            (self.mast * 0.824, pos.y + (0.174 if pos.y < 0 else -0.174)),
        )

    def free_arm(self, u):
        self.brace_post()
        if self.inward:
            self.loose("R", -1, "hips")
        else:
            self.loose("L", 1, "hips")

    def place(self, u):
        self.p.set_pelvis((-0.073 if self.inward else -0.044, 0.011, 0.853))
        angle = radians(32 - 48 * u if self.inward else 2 + 38 * u)
        direction = unit(
            sin(angle),
            -0.281 - 0.232 * u if self.inward else -0.224 if self.front else 0.079,
            -cos(angle),
        )
        length = (self.p.upper_leg_len + self.p.lower_leg_len) * (
            0.988 if self.front or self.inward else 0.972
        )
        self.ankles["L"] = self.joint("upperleg01", "L") + direction * length
        self.ankle_targets = self.ankles
        for side, s in SIDES:
            lead = side == "L" and not self.front and not self.inward
            bent_leg(
                self.p,
                side,
                self.ankles[side],
                unit((0.494 if self.inward else 0.094) * s, -1, 0),
                10 * u if lead else 0,
                -0.253 * u if lead else 0.046,
            )
        update()

    def camera(self, scene):
        frame_camera(
            scene,
            (1.836 if self.inward else 2.149, -5.796 if self.inward else 5.882, 1.496),
            (0.282 if self.inward else -0.197, -0.049, 0.881),
            4.605,
            68,
        )
