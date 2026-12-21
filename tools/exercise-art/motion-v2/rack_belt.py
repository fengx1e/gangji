"""A fitted lifting belt with two chain legs and a freely hanging plate."""

from math import cos, degrees, pi, sin

import numpy as np
from freebody import rot
from mathutils import Vector
from studio import update
from variants import patch


def hips(owner):
    return 0.5 * (owner.joint("upperleg01", "L") + owner.joint("upperleg01", "R"))


class Belt:
    def __init__(self, q, dip):
        pf = q.pf
        self.belt = pf.empty("Waist belt")
        self.belt.rotation_mode = "QUATERNION"
        self.load = pf.empty("Pendant and straps")
        self.load.rotation_mode = "QUATERNION"
        # Fit supporting planes around an actual band of the evaluated waist.
        v = (patch(q, "trunk") - np.array(hips(q))) @ np.array(rot(q.pitch))
        v = v[abs(v[:, 2] - 0.082) < 0.025, :2]
        n = 18
        angles = [i * 2 * pi / n - pi / 2 for i in range(n)]
        normals = np.array([[cos(a), sin(a)] for a in angles])
        offsets = (normals @ v.T).max(axis=1) + 0.0048
        corners = [
            np.linalg.solve(normals[[i - 1, i]], offsets[[i - 1, i]]) for i in range(n)
        ]
        self.anchor = Vector((0, -offsets[0] - 0.008, 0.082))
        for i, a in enumerate(angles):
            u, w = corners[i], corners[(i + 1) % n]
            p = (u + w) * 0.5
            pf.box(
                "Waistband",
                (0.012, float(np.linalg.norm(w - u)) + 0.002, 0.044),
                (*p, 0.082),
                (0, 0, degrees(a)),
                "pad",
                0.002,
                self.belt,
            )
        self.clasp = pf.box(
            "Buckle",
            (0.105, 0.018, 0.047),
            self.anchor,
            mat="frame_mid",
            parent=self.belt,
        )
        q.extra_contacts["belt / waist"] = ("trunk", self.clasp)
        self.dip = dip
        self.drop = 0.568 if dip else 0.484
        self.mass = pf.cyl(
            "Disc",
            0.153,
            0.046,
            (0, 0, -self.drop),
            (0, 90, 0),
            "plate",
            48,
            0.004,
            self.load,
        )
        for s in (-1, 1):
            pf.cyl(
                "Plate face",
                0.129,
                0.006,
                (s * 0.024, 0, -self.drop),
                (0, 90, 0),
                "rubber",
                48,
                0.002,
                self.load,
            )
            pf.cyl(
                "Steel ring",
                0.038,
                0.013,
                (s * 0.031, 0, -self.drop),
                (0, 90, 0),
                "steel",
                24,
                0.002,
                self.load,
            )
            pin = (s * 0.035, 0, -self.drop)
            if dip:
                # A two-point plate hanger keeps its webbing in front of the knees.
                clip = (s * 0.033, -0.094, -self.drop + 0.053)
                pf.place_frame_bar(
                    "Plate hanger", clip, pin, 0.007, "frame_mid", self.load
                )
                pf.place_frame_bar(
                    "Load strap", (s * 0.041, 0, 0), clip, 0.0065, "steel", self.load
                )
            else:
                pf.place_frame_bar(
                    "Load strap", (s * 0.043, 0, 0), pin, 0.0065, "steel", self.load
                )
        pf.cyl(
            "Pin",
            0.019,
            0.088,
            (0, 0, -self.drop),
            (0, 90, 0),
            "frame",
            parent=self.load,
        )
        self.move(q)
        update()

    def move(self, q):
        frame = rot(q.pitch)
        self.belt.location = hips(q)
        self.belt.rotation_quaternion = frame.to_quaternion()
        self.load.location = self.belt.location + frame @ self.anchor
        self.load.rotation_quaternion = rot(18 if self.dip else 0).to_quaternion()
        return self.belt, self.load

    def measure(self, q, contact, p, ids):
        # The suspension point and plate centre stay exactly one chain apart.
        buckle = self.clasp.matrix_world.translation
        plate = self.mass.matrix_world.translation
        contact["suspension / buckle"] = (
            1000 * (self.load.matrix_world.translation - buckle).length
        )
        contact["strap length"] = 1000 * abs((plate - buckle).length - self.drop)
        if self.dip:
            from qa_check import signed

            for side in ("L", "R"):
                contact["leg / plate." + side] = 1000 * abs(
                    signed(p[ids["leg." + side]], self.mass).min()
                )
