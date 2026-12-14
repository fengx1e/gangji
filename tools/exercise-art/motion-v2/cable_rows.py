"""Seated footboard, standing, supported high and kneeling rows."""

from math import cos, pi, sin, sqrt

from batch_templates import bent_leg, unit
from freebody import rot
from mathutils import Matrix, Vector
from pulley_body import PulleyBody
from rigging import SIDES, grip_axis
from studio import frame_camera, update
from upper import lean
from variants import patch


class CableRow(PulleyBody):
    def config(self):
        self.style = self.params["body_setup"]
        self.high = self.style == "prone"
        self.v = self.attach == "v_handle"
        self.wide = self.params.get("grip_width") == "wide"
        self.foots = self.style == "seated"
        self.bent = self.style == "hinge"
        self.kneel = self.style == "kneeling"
        if self.attach == "straight_bar":
            self.half = 0.31 if self.wide else 0.208
        if self.v:
            self.half = 0.105
        if self.foots or self.bent:
            self.balanced = tuple(
                0.5 - 0.5 * cos(pi * max(0, min((i - 1) / 24, 1, (89 - i) / 34)))
                for i in range(1, 91)
            )
            self.poses = (1, 13, 35)
        if self.foots:
            self.foot_floor = dict.fromkeys(self.fixed, None)
            self.ankles = {
                side: Vector(
                    (
                        s * 0.147,
                        -0.719 if self.v else -0.706,
                        0.195 if self.v else 0.211,
                    )
                )
                for side, s in SIDES
            }
        if self.high:
            self.ankles = {
                side: Vector((s * 0.252, -0.393, 0.067)) for side, s in SIDES
            }
        if self.kneel:
            self.knee_setup()

    def knee_setup(self):
        self.h = 0.065
        self.z = 0.069
        self.place(0.0)
        self.h += 0.0123 - float(patch(self, "leg.L")[:, 2].min())
        self.place(0.0)
        self.z += 0.0125 - float(patch(self, "foot.L")[:, 2].min())
        self.foot_floor = dict.fromkeys(self.fixed, 0.012)
        mat = self.pf.box(
            "Knee mat", (0.606, 0.867, 0.012), (0, 0.191, 0.006), mat="rubber"
        )
        for side, _ in SIDES:
            self.extra_contacts["knee." + side] = ("leg." + side, mat)

    def construct(self):
        if self.foots or self.high:
            z = float(patch(self, "trunk")[:, 2].min()) - 0.001
            self.seat_at((0, 0.019, z), (0.352, 0.336))
            if self.high:
                basis = rot(30)
                normal = basis @ unit(0, 1, 0)
                chest = self.joint("spine02")
                point = (
                    chest
                    + basis @ Vector((0, 0, 0.148))
                    - normal
                    * (
                        normal.dot(chest)
                        - float((patch(self, "trunk") @ normal).min())
                        + 0.032
                    )
                )
                self.chest_pad = self.pf.pad(
                    "Chest rest", (0.238, 0.062, 0.246), point, (30, 0, 0)
                )
                low = point - basis @ Vector((0, 0.059, 0.056))
                self.pf.place_frame_bar(
                    "Chest pad mast", low, (0, low.y, 0.03), 0.03, mat="frame"
                )
                self.pf.box(
                    "Chest base", (0.093, abs(low.y), 0.045), (0, low.y / 2, 0.025)
                )
            else:
                normal = rot(-59) @ unit(0, 0, 1)
                center = self.ankles["L"] + rot(-59) @ Vector((0, -0.066, 0))
                center -= normal * (
                    normal.dot(center)
                    - float((patch(self, "foot.L") @ normal).min())
                    + 0.022
                )
                for side, s in SIDES:
                    pos = Vector((s * center.x, center.y, center.z))
                    plate = self.pf.box(
                        "Tread", (0.194, 0.343, 0.042), pos, (-59, 0, 0), mat="rubber"
                    )
                    self.extra_contacts["tread." + side] = ("foot." + side, plate)
                    self.pf.place_frame_bar(
                        "Tread post",
                        pos - normal * 0.032,
                        (pos.x, pos.y - 0.092, 0.05),
                        0.023,
                        mat="frame",
                    )
                self.pf.box(
                    "Tread beam", (0.438, 0.09, 0.07), (0, center.y - 0.092, 0.043)
                )
                self.pf.box("Base rail", (0.096, 1.1, 0.06), (0, -0.55, 0.038))
        super().construct()

    def place(self, u):
        if self.kneel:
            self.p.set_pelvis((0, 0, 0.55))
            self.rig.location += (
                Vector((0, 0, self.h + self.p.upper_leg_len))
                - (self.joint("upperleg01", "L") + self.joint("upperleg01", "R")) * 0.5
            )
            update()
            for side, s in SIDES:
                x = self.joint("upperleg01", side).x
                bent_leg(
                    self.p,
                    side,
                    Vector(
                        (
                            x,
                            sqrt(self.p.lower_leg_len**2 - (self.z - self.h) ** 2),
                            self.z,
                        )
                    ),
                    unit(0, 0, -1),
                    178,
                    0.015,
                )
        elif self.foots:
            self.p.set_pelvis((0, 0.03, 0.526))
            self.feet(self.ankles, dict.fromkeys(self.fixed, -59), 0.052, 0.02)
        elif self.high:
            self.p.set_pelvis((0, 0, 0.54), pitch_deg=30)
            self.feet(self.ankles, {}, 0.38)
        elif self.bent:
            self.p.set_pelvis((0, 0.15, 0.791), pitch_deg=45)
            self.feet(self.ankles, {})
        else:
            super().place(u)
        self.p.set_spine(head_pitch_deg=-14 if self.high or self.bent else 0)
        for side, s in self.hands:
            self.p.set_clavicle(side, 4 - 8 * u, 6 - 12 * u)
        update()

    def outlet(self, side):
        x = (
            0
            if self.half
            else (0.327 if self.kneel else 0.232) * (1 if side == "L" else -1)
        )
        y = -1.102 if self.foots or self.high or self.bent else -0.931
        z = (
            1.604
            if self.high
            else 0.148
            if self.bent
            else (0.692 if self.v else 0.765)
            if self.foots
            else 0.819
            if self.kneel
            else 1.21
        )
        return (x, y, z), (0, -1, 0)

    def path(self, side, s, u):
        a = -74 + 111 * u
        b = -82 - 5 * u
        spread = 0.14 + 0.155 * u
        axis = None
        if self.wide:
            a = -72 + 101 * u
            spread = 0.24 + 0.61 * u
            b = -92 - 19 * u
        if self.v:
            a = -64 + 90 * u
            spread = 0.05 + 0.335 * u
            b = -78 - 15 * u
            if self.foots:
                a = -53 + 80 * u
                b = -59 - 15.3 * u - 12.4 * sin(pi * u)
            aim = Vector(
                (
                    0,
                    self.runs["L"].anchor.y + 0.417,
                    self.runs["L"].anchor.z - (0.691 if self.foots else 1.174),
                )
            )
            axis = unit(0, -aim.z, aim.y)
        if self.grip in ("rotating", "supinated"):
            a = -74 + 101 * u
        if self.bent:
            a, b = -37 + 112 * u, -49 - 2 * u
        if self.high:
            a, b = -114 + 159 * u, -132 + 50 * u
        upper = (lean(a) + Vector((s * spread, 0, 0))).normalized()
        fore = (lean(b) + Vector((-s * 0.207 * u, 0, 0))).normalized()
        if self.half is not None:
            sh = self.joint("upperarm01", side)
            x = (
                s * (self.half + (0.035 if self.v else 0))
                - sh.x
                - self.p.upper_arm_len * upper.x
            ) / (self.p.lower_arm_len + 0.054)
            fore = fore * sqrt(1 - x * x) + Vector((x, 0, 0))
            if not self.v:
                axis = unit(s, 0, 0)
        if self.grip == "rotating":
            axis = Matrix.Rotation(-s * pi * u, 3, fore) @ grip_axis(
                fore, "pronated", s
            )
        return self.segments(side, s, upper, fore, axis)

    def camera(self, scene):
        if self.foots and self.v:
            return frame_camera(scene, (6.871, 0.898, 1.02), (0, -0.58, 0.86), 4.25, 69)
        if self.kneel:
            return frame_camera(scene, (5.57, 2.38, 1.42), (0, -0.35, 0.869), 4.74, 69)
        frame_camera(scene, (5.34, 2.732, 1.67), (0, -0.55, 0.874), 4.39, 69)
