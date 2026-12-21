"""Matched thigh cushions and foot supports on an opposed pair of swing arms."""

from math import radians

import numpy as np
from batch_templates import bent_leg, unit
from freebody import rot
from lower_station import Lower
from mathutils import Vector
from rigging import SIDES
from studio import update


class HipPair(Lower):
    def init_pose(self):
        self.out = self.params["lower_variant"] == "abduction"
        self.base_z = 0.638
        self.eye = (1.947, -5.089, 1.97)
        self.focus = (0, -0.131, 0.659)
        self.sweep = 34 if self.out else -34

    def place(self, u):
        self.p.set_pelvis((0, 0, self.base_z))
        for side, s in SIDES:
            hip = self.joint("upperleg01", side)
            deg = s * ((7 if self.out else 41) + self.sweep * u)
            m = rot(deg, "Z")
            ankle = hip + m @ Vector((0, -0.452, -0.422))
            self.ankle_targets[side] = ankle
            bent_leg(self.p, side, ankle, m @ unit(0, -1, 0.05), 0, radians(abs(deg)))
        update()

    def construct(self):
        p = self.cushion()
        if self.out:
            self.seat.location.z -= 0.0024
            self.eye = (2.17, 5.18, 1.486)
        self.rest(False, 0.86, 0.235, 0.334, p)
        self.side_grips(0.696, -0.041, 0.286)
        # The driven sector below the seat turns the linked vertical pivots in opposition.
        self.drive((-0.331, 0.191, 0.382), radians(54), 0.273)
        self.pf.box(
            "Opposed gearcase",
            (0.492, 0.173, 0.087),
            (0, -0.043, 0.233),
            mat="frame_mid",
        )
        self.pf.place_frame_bar(
            "Transfer", (-0.326, 0.191, 0.382), (-0.199, 0.012, 0.239), 0.039
        )
        for side, s in SIDES:
            hip = self.joint("upperleg01", side)
            pivot = Vector((hip.x, hip.y, 0.235))
            yaw = s * (7 if self.out else 41)
            m = rot(yaw, "Z")
            r = self.rocker(side, pivot, radians(s * self.sweep), axis=(0, 0, 1))
            self.pf.cyl("Vertical pivot", 0.047, 0.193, pivot)
            skin = (self.skin("leg." + side) - np.array(pivot)) @ np.array(m)
            knee = m.transposed() @ (self.joint("lowerleg01", side) - pivot)
            y = knee.y + 0.065
            band = skin[
                (abs(skin[:, 1] - y) < 0.069) & (abs(skin[:, 2] - knee.z) < 0.09)
            ]
            facing = s * (1 if self.out else -1)
            depth = float((facing * band[:, 0]).max())
            x = facing * (depth + 0.031)
            c = m @ Vector((x, y, knee.z))
            pad = self.pf.pad(
                "Thigh bolster", (0.06, 0.138, 0.18), c, (0, 0, yaw), r.root
            )
            r.track(pad)
            self.extra_contacts["thigh." + side] = ("leg." + side, pad)
            pts = self.skin("foot." + side)
            height = float(pts[:, 2].min() - 0.0006)
            foot = self.ankle_targets[side] + m @ Vector((0, -0.057, 0))
            foot.z = height - 0.026
            local = foot - pivot
            step = self.pf.box(
                "Rotating footplate",
                (0.158, 0.308, 0.052),
                local,
                (0, 0, yaw),
                "pad",
                0.01,
                r.root,
            )
            r.track(step)
            self.extra_contacts["step." + side] = ("foot." + side, step)
            post = m @ Vector((x, y, 0))
            self.link(r, (0, 0, 0.01), post)
            self.link(r, post, c - Vector((0, 0, 0.081)))
            below = local - Vector((0, 0, 0.041))
            down = Vector((post.x, post.y, below.z))
            self.link(r, post, down, 0.021)
            self.link(r, down, below, 0.019)
        self.pf.box("Central rail", (0.061, 0.367, 0.063), (0, 0.079, 0.035))
        self.pf.box("Crossfoot", (0.716, 0.098, 0.053), (0, 0.186, 0.028))
