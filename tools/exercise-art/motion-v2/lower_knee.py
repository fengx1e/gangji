"""Fixed knee axes, calibrated distal pads and a distinct hip-driven kick plate."""

from math import radians

import numpy as np
from batch_templates import bent_leg
from freebody import rot
from lower_station import Lower, tangent_z
from mathutils import Vector
from rigging import SIDES
from studio import update

Z = Vector((0, 0, 1))
Y = Vector((0, 1, 0))


class Knee(Lower):
    def init_pose(self):
        self.extension = self.ex.motion == "腿屈伸"
        self.kick = self.ex.motion == "后踢腿"
        self.seated = self.layout == "seated"
        self.prone = self.layout == "prone"
        self.kneeling = self.layout == "kneeling"
        self.fixed["R"] = self.single
        self.base_z = (
            0.671
            if self.seated
            else 0.863
            if self.prone
            else 1.044
            if not self.kick
            else 0.925
        )
        self.thigh = -85 if self.seated else 79 if self.prone else 0
        self.start = (
            -73
            if self.seated and not self.extension
            else 91
            if self.prone
            else 67
            if self.kick
            else 12
            if self.kneeling
            else 3
        )
        self.end = (
            -74
            if self.extension
            else 17
            if self.seated
            else 187
            if self.prone
            else 131
            if self.kick
            else 112
        )
        if self.prone:
            self.eye = (-4.5 if self.single else 4.8, 3.43, 1.76)
            self.focus = (0, 0, 0.731)
        elif self.kneeling:
            self.eye = (-4.8, 3.27, 1.32)
            self.focus = (0, 0, 0.688)
        else:
            self.eye = (-4.15 if self.single else 4.39, -4.77, 1.46)

    def place(self, u):
        self.p.set_pelvis(
            (0, 0, self.base_z),
            pitch_deg=82 if self.prone else 55 if self.kneeling else 0,
        )
        self.p.set_spine(head_pitch_deg=-18 if not self.seated else 0)
        for side, s in SIDES:
            reset = self.single and side == "R"
            a = self.thigh + (-25 + 64 * u if self.kick and not reset else 0)
            b = self.start + (self.end - self.start) * (0 if reset else u)
            if reset and self.kneeling:
                b = 95
            thigh = rot(a)
            shin = rot(b)
            hip = self.joint("upperleg01", side)
            knee = hip - self.p.upper_leg_len * (thigh @ Z)
            ankle = knee - self.p.lower_leg_len * (shin @ Z)
            self.ankle_targets[side] = ankle
            bent_leg(
                self.p, side, ankle, -(thigh @ Y), b + (12 if self.prone else 3), 0.0
            )
        update()

    def construct(self):
        if self.prone:
            self.lie()
        elif self.kneeling:
            self.kneel()
        else:
            self.sit_down()
        joint = self.joint("upperleg01" if self.kick else "lowerleg01", "L")
        pivot = Vector((0.385 if self.single else -0.399, joint.y, joint.z))
        self.joint_center = joint.copy()
        r = self.drive(pivot, radians(self.end - self.start), 0.276)
        if self.kick:
            self.platform(r)
        else:
            m = rot(self.start)
            skin = (self.skin("leg.L") - np.array(joint)) @ np.array(m)
            radius = 0.065
            z = -0.346
            near = abs(skin[:, 2] - z) < radius
            reach = np.sqrt(radius**2 - (skin[near, 2] - z) ** 2)
            sign = -1 if self.extension else 1
            y = sign * (float((sign * skin[near, 1] + reach).max()) + 0.0006)
            center = joint + m @ Vector((0, y, z))
            if not self.single:
                center.x = 0
            pad = self.roller(
                r, center, 0.167 if self.single else 0.424, radius, "Ankle roller"
            )
            for side, s in SIDES:
                if self.single and side == "R":
                    continue
                self.extra_contacts["lower leg." + side] = ("leg." + side, pad)

    def sit_down(self):
        skin = self.cushion()
        self.rest(False, 0.938, 0.249, 0.395, skin)
        self.side_grips(0.673, -0.134)
        self.seat.scale.y = 1.24 if self.extension else 1.045
        self.seat.location.y = -0.114 if self.extension else -0.091
        self.pf.box("Base runner", (0.065, 0.541, 0.061), (0, -0.209, 0.031))
        if self.extension:
            edge = self.pf.cyl(
                "Seat bolster", 0.041, 0.337, (0, -0.301, 0.552), (0, 90, 0), "pad"
            )
            for side, s in SIDES:
                self.extra_contacts["seat front." + side] = ("leg." + side, edge)
        else:
            y = -0.324
            z = tangent_z(self.skin("leg.L"), y, 0.067)
            bolster = self.pf.cyl(
                "Thigh roller", 0.067, 0.483, (0, y, z), (0, 90, 0), "pad"
            )
            self.pf.box("Roller lock", (0.036, 0.037, 0.288), (-0.235, y, z - 0.144))
            self.pf.box(
                "Thigh cleat", (0.045, 0.316, 0.05), (-0.235, y + 0.139, z - 0.285)
            )
            self.pf.box(
                "Thigh anchor", (0.246, 0.047, 0.05), (-0.121, -0.05, z - 0.285)
            )
            for side, s in SIDES:
                self.extra_contacts["upper thigh." + side] = ("leg." + side, bolster)

    def lie(self):
        # Set the thoracic support in the trunk plane; leave the knees over the edge.
        m = rot(-8)
        pts = self.skin("trunk", "leg.L", "leg.R")
        q = pts @ np.array(m)
        band = q[(abs(q[:, 0]) < 0.182) & (q[:, 1] > -0.564) & (q[:, 1] < 0.183)]
        top = float(band[:, 2].min() - 0.0012)
        center = m @ Vector((0, -0.19, top - 0.037))
        self.chest_pad = self.pf.pad(
            "Prone cushion", (0.368, 0.748, 0.074), center, (-8, 0, 0)
        )
        abdominal = q[(abs(q[:, 0]) < 0.182) & (q[:, 1] > -0.268) & (q[:, 1] < 0.175)]
        height = float(abdominal[:, 2].min() - 0.001)
        pelvic = self.pf.pad(
            "Pelvic wedge",
            (0.363, 0.431, 0.049),
            m @ Vector((0, -0.049, height - 0.0245)),
            (-8, 0, 0),
        )
        self.extra_contacts["pelvis / cushion"] = ("trunk", pelvic)
        for y in (-0.405, 0.085):
            p = m @ Vector((0, y, top - 0.065))
            self.pf.box("Trestle", (0.092, 0.077, p.z), (0, p.y, p.z * 0.5))
            self.pf.box("Crossfoot", (0.516, 0.12, 0.058), (0, p.y, 0.029))
        self.pf.box("Bench keel", (0.085, 0.937, 0.053), (0, -0.025, 0.03))
        self.front(0.734, 0.725)

    def kneel(self):
        pts = self.skin("leg.R")
        knee = self.joint("lowerleg01", "R")
        z = float(pts[(pts[:, 1] < knee.y + 0.19), 2].min() - 0.001)
        pad = self.pf.pad(
            "Knee pad", (0.177, 0.318, 0.067), (-0.111, knee.y + 0.065, z - 0.0335)
        )
        self.extra_contacts["support knee"] = ("leg.R", pad)
        self.pf.box(
            "Kneeling support",
            (0.087, 0.074, z - 0.065),
            (-0.111, knee.y + 0.07, (z - 0.065) / 2),
        )
        self.pf.box("Kneeling base", (0.535, 0.156, 0.048), (0, knee.y + 0.07, 0.024))
        self.front(0.697, 1.188 if not self.kick else 0.925)

    def front(self, length, z):
        for side, s in SIDES:
            x = s * 0.248
            self.rail(
                side,
                (x, -length, z),
                (0, 0, -1),
                (0, -1, -0.213),
                (0.728 * s, 0.1, -1),
                0.295,
                (x, -length, z - 0.226),
            )
            self.pf.box(
                "Stanchion", (0.058, 0.058, z - 0.184), (x, -length, (z - 0.184) * 0.5)
            )
        self.pf.box("Grip crossbar", (0.637, 0.101, 0.051), (0, -length, 0.026))
        self.pf.box(
            "Connector",
            (0.071, length + 0.398, 0.045),
            (0, 0.195 - length * 0.5, 0.024),
        )

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        point = self.joint("upperleg01" if self.kick else "lowerleg01", "L")
        contact["pivot alignment"] = 1000 * (point - self.joint_center).length
        if self.single:
            contact["passive foot"] = (
                1000
                * (
                    self.foot_anchors["R"].matrix_world.translation
                    - self.joint("foot", "R")
                ).length
            )

    def setup(self):
        super().setup()
        if self.kick:
            for side, s in SIDES:
                p = self.skin("fore." + side)
                y = float(
                    (self.joint("lowerarm01", side).y + self.joint("wrist", side).y) / 2
                )
                band = p[abs(p[:, 1] - y) < 0.094]
                z = float(band[:, 2].min() - 0.001)
                x = s * 0.31
                pad = self.pf.pad(
                    "Elbow support", (0.149, 0.188, 0.061), (x, y, z - 0.0305)
                )
                self.extra_contacts["forearm." + side] = ("fore." + side, pad)
                self.pf.box(
                    "Elbow pedestal", (0.054, 0.054, z - 0.058), (x, y, (z - 0.058) / 2)
                )
                self.pf.box("Elbow base", (0.083, 0.448, 0.041), (x, y, 0.021))

    def platform(self, r):
        foot = self.skin("foot.L")
        m = rot(self.start + 3)
        ankle = self.ankle_targets["L"]
        p = (foot - np.array(ankle)) @ np.array(m)
        depth = float(p[:, 2].min() - 0.0008)
        local = ankle + m @ Vector((0, -0.048, depth - 0.027)) - r.anchor
        step = self.pf.box(
            "Kick plate",
            (0.168, 0.318, 0.054),
            local,
            (self.start + 3, 0, 0),
            "pad",
            0.013,
            r.root,
        )
        r.track(step)
        self.extra_contacts["sole / step"] = ("foot.L", step)
        post = local - m @ Z * 0.051
        corner = Vector((0, post.y, post.z))
        self.link(r, (0, 0, 0), corner, 0.027)
        self.link(r, corner, post, 0.027)
