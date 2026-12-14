"""Seated rotations and reclined leg paths."""

from math import radians, sin

from batch_templates import bent_leg, unit
from freebody import FreeBody, flat_frame, rot, spread_hand
from mathutils import Vector
from rigging import SIDES
from studio import frame_camera
from variants import patch


class Wiper(FreeBody):
    open_palm = True

    def setup(self):
        self.fixed = dict.fromkeys(self.fixed, False)
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.ground_contacts = ("hand.L", "hand.R")
        self.floor_back = True
        self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")
        for side, s in SIDES:
            spread_hand(self.p, side, s)

    def place(self, u):
        a = 68 * u
        lift = abs(sin(radians(a)))
        self.p.set_pelvis(
            (0.026 * u, 0, 0.036 + 0.101 * lift), pitch_deg=-90, roll_deg=a
        )
        self.p.set_spine(twist_z_deg=-a, head_pitch_deg=-7)
        self.ankle_targets = {}
        m = rot(a, "Y")
        for side, s in SIDES:
            hip = self.joint("upperleg01", side)
            ankle = hip + m @ unit(-s * 0.054, -0.048, 1) * 0.807
            self.ankle_targets[side] = ankle
            bent_leg(self.p, side, ankle, unit(0, 1, 0), -152, 0.03)
            from lateral_floor import tilt_sole

            tilt_sole(self, side, m)

    def arms(self, u):
        for side, s in SIDES:
            m = flat_frame(s, 87)
            self.palm(
                side,
                (0.664 * s, 0.416, 0.0274),
                unit(0.09 * s, -0.15, -1),
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )

    def measure(self, u, p, ids, patches, pen, contact):
        for k in ("foot", "leg"):
            pen[k] = 1000 * patches[k + ".L"].overlap(patches[k + ".R"])

    def camera(self, scene):
        frame_camera(scene, (0.42, -5.15, 4.01), (0, 0.203, 0.353), 4.38, 68)


class Twist(FreeBody):
    open_palm = True
    floor_back = True

    def setup(self):
        self.h = 0.067
        for side, s in SIDES:
            self.ankles[side] = Vector((s * 0.122, -0.487, 0.061))
            spread_hand(self.p, side, s)
        self.place(0)
        self.h += 0.001 - float(patch(self, "trunk")[:, 2].min())
        for side, s in SIDES:
            self.ankles[side].z += 0.0006 - float(
                patch(self, "foot." + side)[:, 2].min()
            )

    def place(self, u):
        self.p.set_pelvis((0, 0, self.h), pitch_deg=-45)
        self.p.set_spine(
            flex_x_deg=9 * abs(u),
            twist_z_deg=57 * u,
            side_y_deg=-27 * u,
            head_pitch_deg=14,
        )
        self.feet(self.ankles, dict.fromkeys(self.fixed, -31))

    def arms(self, u):
        t = abs(u)
        m = rot(69 * u, "Z") @ rot(104 * t - 26)
        center = Vector((0.314 * u, -0.045 + 0.068 * t, 0.371 - 0.178 * t))
        for side, s in SIDES:
            wrist = center + m @ Vector((s * 0.031, 0, 0))
            self.palm(
                side,
                wrist,
                unit(s * 1.4, 0.431, -0.71),
                m @ unit(-0.055 * s, -1, 0),
                m @ unit(-s, 0, 0),
                True,
            )

    def measure(self, u, p, ids, patches, pen, contact):
        a = "hand.L"
        b = "hand.R"
        pen["palms"] = 1000 * patches[a].overlap(patches[b])
        contact["palms"] = 1000 * min(
            patches[a].bvh.find_nearest(v)[3] for v in p[ids[b]][::24]
        )
        if abs(u) > 0.995:
            contact["floor tap"] = 1000 * min(
                abs(float(p[ids[k], 2].min())) for k in (a, b)
            )

    def camera(self, scene):
        frame_camera(scene, (1.36, -5.14, 2.34), (0, -0.093, 0.407), 2.89, 68)
