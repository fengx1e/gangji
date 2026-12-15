"""Side-lying 45-degree Roman chair with paired ankle anchors."""

import numpy as np
from batch_templates import bent_leg, unit
from freebody import rot
from mathutils import Vector
from rear_frame import Station, X, Y, Z, tangent
from rigging import SIDES
from studio import update


class Lateral(Station):
    def init(self):
        self.center = Z * 0.987
        self.base = rot(-45, "Y")
        self.ankles = {
            side: self.center + self.base @ Vector((s * 0.119, 0, -0.806))
            for side, s in SIDES
        }
        self.focus = (0, 0, 0.91)
        self.eye = (1.855, -5.35, 1.848)

    def place(self, u):
        m = self.base
        self.set_hips(self.center, roll=-45)
        self.p.set_spine(side_y_deg=27 - 55 * u)
        for side, s in SIDES:
            ankle = self.ankles[side]
            bent_leg(self.p, side, ankle, m @ Vector((s * 0.1, -1, 0)), 0, 0)
            name = "foot." + side
            inv = self.rig.matrix_world.inverted()
            frame = (
                inv.to_3x3() @ m @ self.p.bones[name].matrix_local.to_3x3()
            ).to_4x4()
            frame.translation = inv @ ankle
            self.p.pose[name].matrix = frame
            update()

    def arms(self, u):
        basis = (
            (
                self.rig.matrix_world
                @ self.p.pose["head"].matrix
                @ self.p.bones["head"].matrix_local.inverted()
            )
            .to_3x3()
            .normalized()
        )
        for side, s in SIDES:
            self.palm(
                side,
                self.joint("head") + basis @ Vector((s * 0.139, 0.045, 0.025)),
                basis @ unit(s, 0.06, 0),
                basis @ unit(-0.665 * s, 0.515, 0.811),
                basis @ unit(-0.55 * s, -1, 0),
                True,
            )

    def construct(self):
        m = self.base
        pf = self.pf

        def world(x, y, z):
            return self.center + m @ Vector((x, y, z))

        def local(key):
            return (self.skin(key) - np.array(self.center)) @ np.array(m)

        leg = local("leg.R")
        offset = leg[(leg[:, 2] > -0.267) & (leg[:, 2] < -0.03), 0].min() - 0.051
        c = world(offset, 0, -0.149)
        pad = pf.pad("Side support", (0.1, 0.32, 0.225), c, (0, -45, 0))
        self.extra_contacts["lateral hip"] = ("leg.R", pad)
        z = local("foot.R")[:, 2].min() - 0.024
        plate = pf.box(
            "Inclined tread",
            (0.462, 0.32, 0.046),
            world(0, -0.052, z),
            (0, -45, 0),
            "frame_mid",
        )
        stop = self.ankles["L"] + m @ Z * 0.079
        depth = tangent(self.skin("leg.L"), stop, m @ Z, Y, 0.06)
        post = world(0, depth, -0.727)
        roller = pf.cyl("Ankle lock", 0.06, 0.472, post, (0, 45, 0), "pad", 48, 0.004)
        for side, s in SIDES:
            self.extra_contacts["roller." + side] = ("leg." + side, roller)
            self.extra_contacts["tread." + side] = ("foot." + side, plate)
            socket = post + m @ X * (s * 0.248)
            pf.place_frame_bar("Axle", post, socket, 0.019, "steel")
            pf.place_frame_bar("Clamp", socket, world(s * 0.237, 0, z), 0.026)
        root = world(0, -0.02, z - 0.035)
        pf.place_frame_bar(
            "Tread bracket",
            world(-0.23, -0.02, z - 0.035),
            world(0.23, -0.02, z - 0.035),
            0.023,
        )
        self.footing(-0.2, 0.213, 0.88)
        pf.place_frame_bar("Foot post", root, (0.303, 0, 0.026), 0.036)
        pf.place_frame_bar("Hip post", c - m @ X * 0.057, (-0.299, 0, 0.035), 0.04)
        pf.place_frame_bar("Base stay", (-0.30, 0, 0.036), (0.318, 0, 0.036), 0.031)
        pf.place_frame_bar("Tie", c - m @ X * 0.057, root - m @ X * 0.204, 0.034)

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        for side, _ in SIDES:
            head = patches["head"].bvh
            contact["palm / occiput." + side] = (
                min(head.find_nearest(a)[3] for a in p[ids["hand." + side]]) * 1000
            )
