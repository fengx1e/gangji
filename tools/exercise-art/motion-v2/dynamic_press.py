"""Impulse, overhead support and isometric ranges."""

from math import atan2, degrees, sqrt

import numpy as np
from bar_power import window
from batch_templates import bent_leg, ramp, unit
from free_core import peak
from free_squats import Folded
from freebody import FreeBody, flat_frame, rot, spread_hand
from hold_floor import HOLD, High
from mathutils import Vector
from push_floor import Press
from rigging import SIDES
from studio import frame_camera, update
from variants import patch


class Launch(Press):
    balanced = "circuit"
    poses = (1, 30, 51)

    def setup(self):
        self.clap = "clap" in self.params["modifiers"]
        self.correction_times = tuple(i / 42 for i in range(1, 42))
        super().setup()
        if not self.clap:
            self.bottom = 0.18
            self.pole = 1.14

    def correct_fold(self, body, pose, u, delta):
        if not self.clap:
            delta *= 1.28

    def air(self, u):
        return (
            window(u, 0.435, 0.553, 0.571, 0.691)
            if self.clap
            else window(u, 0.467, 0.552, 0.568, 0.656)
        )

    def phases(self, u):
        down = window(u, 0, 0.314, 0.337, 0.435 if self.clap else 0.467)
        landing = window(u, 0.691 if self.clap else 0.656, 0.789, 0.796, 1)
        return (
            down + 0.479 * landing - (0.358 if self.clap else 0.154) * self.air(u),
            0,
            0,
        )

    def arms(self, u):
        h = self.air(u)
        k = h if self.clap else 0
        for side, s in SIDES:
            x = self.width * (1 - k) + 0.0274 * k
            wrist = Vector(
                (
                    s * x,
                    self.y - 0.061 * k,
                    self.high + (0.291 if self.clap else 0.072) * h,
                )
            )
            m = rot(s * 90 * k, "Y") @ flat_frame(s, 5 - 15 * k)
            self.palm(
                side,
                wrist,
                unit(s * (self.pole + 0.57 * k), 1, 0.045 - 0.18 * k),
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )

    def measure(self, u, p, ids, patches, pen, contact):
        if self.air(u) < 1.0e-6:
            super().measure(u, p, ids, patches, pen, contact)
        else:
            pen["palms"] = 1000 * patches["hand.L"].overlap(patches["hand.R"])
            if self.clap and self.air(u) > 0.999:
                contact["clap"] = 1000 * min(
                    patches["hand.L"].bvh.find_nearest(v)[3]
                    for v in p[ids["hand.R"]][::18]
                )
            if self.air(u) > 0.98:
                for side, s in SIDES:
                    contact["clearance." + side] = max(
                        0.0, (0.048 - float(p[ids["hand." + side], 2].min())) * 1000
                    )

    def camera(self, scene):
        frame_camera(
            scene,
            (3.53, -4.046, 1.51) if self.clap else (5.58, -2.71, 1.04),
            (0, 0.023, 0.376),
            3.36 if self.clap else 4.06,
            68,
        )


class Neck(FreeBody):
    open_palm = True
    balanced = HOLD
    poses = (1, 10, 20)

    def setup(self):
        spread_hand(self.p, "L", 1)

    def place(self, u):
        self.p.set_pelvis((0, 0.014, 0.868))
        self.feet(self.ankles, {})

    def arms(self, u):
        self.loose("R", -1, "sides")
        self.palm(
            "L",
            self.joint("head") + Vector((0.113 + 0.003 * (1 - u), -0.032, 0.011)),
            unit(1, -0.31, -0.81),
            unit(-0.26, 0.015, 1),
            unit(-1, 0, 0),
            True,
        )

    def measure(self, u, p, ids, patches, pen, contact):
        contact["temple"] = 1000 * min(
            patches["head"].bvh.find_nearest(v)[3] for v in p[ids["hand.L"]][::13]
        )

    def camera(self, scene):
        frame_camera(scene, (2.11, -5.39, 1.497), (0, -0.018, 0.898), 4.21, 68)


class Planche(High):
    def setup(self):
        self.fly = self.params["hold_position"] == "lockout"
        super().setup()
        self.width = 0.249 if self.fly else 0.218
        self.outward = 87
        self.balanced = tuple(
            window(i, 0, 21, 67, 89) if self.fly else window(i, 0, 14, 74, 89)
            for i in range(90)
        )
        self.poses = (1, 13, 25) if self.fly else (1, 8, 16)
        self.y = -0.483
        self.fixed = dict.fromkeys(self.fixed, False)
        self.curve = []
        for u in np.linspace(0, 1, 12):
            self.place(float(u))
            self.curve.append(
                self.ankle - float(patch(self, "foot.L")[:, 2].min()) + 0.00055
            )

    def launch(self, u):
        return (
            (ramp(min(1, u / 0.67)), ramp((u - 0.64) / 0.36)) if self.fly else (u, 0.0)
        )

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], None if self.launch(u)[1] > 0 else 0.0

    def place(self, u):
        lean, float_up = self.launch(u) if len(self.curve) == 12 else (u, 0)
        self.ankle = (
            0.16
            if len(self.curve) != 12
            else float(np.interp(lean, np.linspace(0, 1, 12), self.curve))
        )
        dist = 0.017 + 0.193 * lean + 0.08 * float_up
        h = self.high + sqrt(0.481**2 - dist**2 - (self.width - 0.206) ** 2)
        z = self.ankle + (h - self.ankle) * float_up
        sh = Vector((0, self.y - dist, h))
        a = Vector((0, sh.y + sqrt(self.span**2 - (h - z) ** 2), z))
        pitch = degrees(atan2(a.y - sh.y, h - z)) - self.rest_angle
        self.p.set_pelvis(sh + (a - sh) * (self.torso / self.span), pitch_deg=pitch)
        self.p.set_spine(head_pitch_deg=-14, flex_x_deg=4 * lean)
        for side, s in SIDES:
            self.p.set_clavicle(side, forward_deg=6 * lean)
        self.rig.location += (
            sh - (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        )
        update()
        self.ankle_targets = {}
        for side, s in SIDES:
            v = a + Vector((s * self.sep, 0, 0))
            self.ankle_targets[side] = v
            bent_leg(
                self.p,
                side,
                v,
                unit(s * 0.07, 0, -1),
                39 + 62 * lean + 42 * float_up,
                0.03,
            )

    def measure(self, u, p, ids, patches, pen, contact):
        Press.measure(self, u, p, ids, patches, pen, contact)

    def camera(self, scene):
        frame_camera(scene, (5.3, -2.24, 1.51), (0, -0.119, 0.314), 4.33, 68)


class Tuck(High):
    balanced = True
    poses = (1, 19, 38)

    def setup(self):
        super().setup()
        self.fixed = dict.fromkeys(self.fixed, False)
        self.sep = 0.095
        self.skin_patches = ("leg.L", "leg.R")

    def place(self, u):
        sh = Vector((0, self.y, self.start))
        self.p.set_pelvis((0, 0, 0.4), pitch_deg=69 + 30 * u)
        self.p.set_spine(head_pitch_deg=-12 + 5 * u, flex_x_deg=13 * u)
        self.rig.location += (
            sh - (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        )
        update()
        self.ankle_targets = {}
        for side, s in SIDES:
            a = Vector((s * self.sep, self.toe - 0.587 * u, self.ankle))
            self.ankle_targets[side] = a
            h = self.joint("upperleg01", side)
            bent_leg(self.p, side, a, unit(0.035 * s, a.z - h.z, h.y - a.y), 41, 0.04)

    def measure(self, u, p, ids, patches, pen, contact):
        Press.measure(self, u, p, ids, patches, pen, contact)
        pen["legs"] = 1000 * patches["leg.L"].overlap(patches["leg.R"])
        for side, s in SIDES:
            for prefix in ("fore.", "upper."):
                pen[prefix + side + " / knee"] = 1000 * patches[prefix + side].overlap(
                    patches["leg." + side]
                )

    def camera(self, scene):
        frame_camera(scene, (5.42, -1.76, 1.463), (0, -0.063, 0.35), 3.91, 68)


class Inverted(High):
    balanced = True
    poses = (1, 19, 38)

    def setup(self):
        super().setup()
        self.width = 0.274
        self.outward = 8
        self.sep = 0.059
        self.act = None
        self.y = 0.069
        self.fixed = dict.fromkeys(self.fixed, False)
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.z = 0.29
        self.place(1.0)
        self.mat = self.pf.pad("Head cushion", (0.354, 0.339, 0.042), (0, 0.25, 0.021))
        self.z += 0.043 - float(patch(self, "head")[:, 2].min())
        self.place(0.0)
        y = float(patch(self, "foot.L")[:, 1].min())
        self.panel = self.pf.box(
            "Backstop", (0.773, 0.042, 1.838), (0, y - 0.022, 0.919), mat="frame"
        )
        self.extra_contacts = {
            f"wall.{side}": ("foot." + side, self.panel) for side, s in SIDES
        }
        self.ground_contacts = ("hand.L", "hand.R")

    def place(self, u):
        top = self.high + sqrt(0.481**2 - (self.width - 0.206) ** 2)
        sh = Vector((0, self.y + 0.106 * u, top + (self.z - top) * u))
        dy = 0.244 + u * 0.106
        lower = Vector((0, self.y - 0.244, sh.z + sqrt(self.span**2 - dy**2)))
        self.p.set_pelvis(
            sh + (lower - sh) * (self.torso / self.span),
            pitch_deg=180 + degrees(atan2(dy, lower.z - sh.z)) - self.rest_angle,
        )
        self.p.set_spine(head_pitch_deg=-4)
        self.rig.location += (
            sh - (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        )
        update()
        self.ankle_targets = {}
        for side, s in SIDES:
            a = lower + Vector((s * self.sep, 0, 0))
            self.ankle_targets[side] = a
            bent_leg(self.p, side, a, unit(0.031 * s, 1, 0.02), 169, 0.027)

    def arms(self, u):
        for side, s in SIDES:
            m = rot(180, "Z") @ flat_frame(s, 11)
            self.palm(
                side,
                (s * self.width, self.y, self.high),
                unit(0.67 * s, -1, 0.01),
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )

    def measure(self, u, p, ids, patches, pen, contact):
        if u > 0.99:
            from qa_check import signed

            contact["head / mat"] = 1000 * abs(
                float(signed(p[ids["head"]], self.mat).min())
            )

    def camera(self, scene):
        frame_camera(scene, (4.51, 3.947, 0.96), (0, 0, 0.936), 4.39, 68)


class Knees(Folded):
    open_palm = True
    balanced = peak()
    poses = (1, 14, 27)

    def setup(self):
        self.posture = "fold"
        self.h = 0.059
        self.z = 0.06
        self.ground_contacts = ("leg.L", "leg.R")
        self.place(0.0)
        self.h += 0.0004 - float(patch(self, "leg.L")[:, 2].min())
        self.place(0.0)
        self.z += 0.0006 - float(patch(self, "foot.L")[:, 2].min())
        self.skin_patches = ("leg.L", "leg.R")

    def place(self, u):
        angle = -38 * u
        knee = Vector((0, -0.178, self.h))
        t = rot(angle) @ unit(0, 0, 1)
        self.p.set_pelvis((0, 0, 0.55), pitch_deg=angle)
        self.p.set_spine()
        self.rig.location += (
            knee
            + self.p.upper_leg_len * t
            - (self.joint("upperleg01", "L") + self.joint("upperleg01", "R")) * 0.5
        )
        update()
        for side, s in SIDES:
            hip = self.joint("upperleg01", side)
            a = Vector(
                (
                    hip.x,
                    knee.y + sqrt(self.p.lower_leg_len**2 - (self.z - knee.z) ** 2),
                    self.z,
                )
            )
            bent_leg(self.p, side, a, -t, 178, 0.015)

    def arms(self, u):
        center = (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        m = self.rig.matrix_world.to_3x3().normalized()
        for side, s in SIDES:
            self.palm(
                side,
                center
                + m @ Vector((-0.024 * s, -0.192 + 0.049 * s, -0.086 + 0.044 * s)),
                m @ unit(0.94 * s, -0.56, -1),
                m @ unit(-s, 0.076, -0.025 - 0.107 * s),
                m @ unit(0.27 * s, 1, 0),
                True,
            )

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        for side, s in SIDES:
            k = self.joint("lowerleg01", side)
            contact["fixed knee." + side] = 1000 * sqrt(
                (k.y + 0.178) ** 2 + (k.z - self.h) ** 2
            )

    def camera(self, scene):
        frame_camera(scene, (4.09, -3.03, 1.53), (0, 0.127, 0.583), 2.88, 68)
