"""Small independent equipment. Closed-chain contacts, no hidden helper meshes."""

from math import cos, pi, sin

import numpy as np
from batch_templates import bent_leg, unit
from lever_frame import frame_station
from lower_station import Lower
from mathutils import Vector
from push_floor import Press
from rigging import SIDES
from studio import update


def small_template(ex):
    if ex.params["equipment"] == "ball" and ex.motion == "俯卧撑":
        return BallPush
    if ex.params["equipment"] == "wheel" and ex.motion == "跪姿展腹":
        from portable_wheel import Wheel

        return Wheel
    raise ValueError("Unsupported small equipment")


def stability_ball(pf, r, c):
    """Molded shallow ribs. The full uncut radius bounds every ridge."""
    from props import _make_mat

    pf.mats["ball"] = _make_mat(
        "Studio / molded ball",
        (0.075, 0.154, 0.185, 1),
        roughness=0.61,
        metallic=0.03,
        spec=0.29,
    )
    obj = pf.sphere("Balance ball", r, c, "ball")
    mesh = obj.data
    mesh.clear_geometry()
    n = 80
    vertices = [(0, 0, -r)]
    faces = []
    for i in range(1, 129):
        a = (i - 64.5) * pi / 129
        radius = r - (0.00098 if i % 5 == 0 and 10 <= i <= 119 else 0)
        for j in range(n):
            t = 2 * pi * j / n
            vertices.append(
                (radius * cos(a) * cos(t), radius * cos(a) * sin(t), radius * sin(a))
            )
            lo = 1 + (i - 1) * n + j
            hi = 1 + (i - 1) * n + (j + 1) % n
            faces.append((0, hi, lo) if i == 1 else (lo - n, hi - n, hi, lo))
            if i == 128:
                faces.append((lo, hi, n * 128 + 1))
    vertices.append((0, 0, r))
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(pf.mats["frame_mid"])
    for f in mesh.polygons:
        f.use_smooth = True
        f.material_index = int(
            abs(f.center.z) < 0.014 or 0.085 < abs(f.center.z) < 0.096
        )
    mesh.update()
    return obj


class BallPush(Press):
    skin = Lower.skin

    def calibrate(self):
        self.radius = 0.277
        self.offset = 0.142
        self.bottom = 0.185
        self.span += 0.0025 * (self.p.upper_leg_len + self.p.lower_leg_len)
        self.pole = 1.285
        self.toe = 0.557
        self.sep = 0.083
        self.ankle = 2 * self.radius + 0.05
        self.origin = Vector((0, self.toe + 0.069, self.radius))
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.skin_patches = ("foot.L", "foot.R", "leg.L", "leg.R")
        self.ball = stability_ball(self.pf, self.radius, self.origin)
        self.extra_contacts = {
            "ball." + side: ("foot." + side, self.ball) for side, _ in SIDES
        }
        for _ in range(2):
            self.geometry()
            self.sample(0)
            self.high += 0.0003 - float(self.skin("hand.L")[:, 2].min())
            q = self.skin("foot.L", "foot.R", "leg.L", "leg.R") - np.asarray(
                self.origin
            )
            radial = self.radius**2 - np.sum(q[:, :2] ** 2, axis=1)
            valid = radial > 0
            self.ankle += 0.0009 + float((np.sqrt(radial[valid]) - q[valid, 2]).max())
        self.geometry()
        update()

    def legs(self, u):
        self.p.set_spine(head_pitch_deg=-10 - 25 * u)
        for side, s in SIDES:
            a = Vector((s * self.sep, self.toe, self.ankle))
            bent_leg(self.p, side, a, unit(0.08 * s, 0, -1), 163, 0.026)

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        pen["between feet"] = patches["foot.L"].overlap(patches["foot.R"]) * 1000
        for side, _ in SIDES:
            pen["shoulder / head." + side] = (
                patches["upper." + side].overlap(patches["head"]) * 1000
            )
        contact["stationary ball"] = (
            self.origin - self.ball.matrix_world.translation
        ).length * 1000
        contact["ball / floor"] = (
            abs(self.ball.matrix_world.translation.z - self.radius) * 1000
        )

    def sample_metrics(self, p, ids):
        sh = self.joint("upperarm01", "L")
        hip = self.joint("upperleg01", "L")
        ankle = self.joint("foot", "L")
        delta = ankle - sh
        height = sh.z + (hip.y - sh.y) * delta.z / delta.y
        return {
            "trunk_mm": float(p[ids["trunk"], 2].min()) * 1000,
            "head_mm": float(p[ids["head"], 2].min()) * 1000,
            "hip_offset_mm": (hip.z - height) * 1000,
        }

    def camera(self, scene):
        frame_station(scene, (5, -4.57, 0.737), (0, -0.082, 0.366), 74)
