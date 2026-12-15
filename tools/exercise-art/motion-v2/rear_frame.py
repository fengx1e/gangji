"""Contact-driven Roman chairs and kneeling posterior-chain supports."""

import numpy as np
from batch_templates import bent_leg, unit
from free_squats import Folded
from freebody import rot
from lever_frame import frame_station
from lower_station import Lower
from mathutils import Vector
from rack_belt import hips
from rigging import SIDES
from studio import update

X, Y, Z = (Vector(a) for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))


def posterior_template(ex):
    if ex.motion == "背伸":
        return Extension
    if ex.motion == "躯干侧屈":
        from rear_lateral import Lateral

        return Lateral
    if ex.motion == "北欧腿弯举":
        from rear_nordic import Nordic

        return Nordic
    if ex.motion == "臀腿抬升":
        from rear_raise import Raise

        return Raise
    raise ValueError("Unknown hip or ankle support")


def tangent(points, base, axis, normal, radius):
    """Surface offset of a roller tangent to the evaluated support strip."""
    q = points - np.array(base)
    signal = q @ np.array(axis)
    near = abs(signal) < radius
    if not near.any():
        raise ValueError("roller misses the intended anatomical strip")
    return (
        float(
            (q[near] @ np.array(normal) + np.sqrt(radius**2 - signal[near] ** 2)).max()
        )
        + 0.001
    )


class Station(Folded):
    skin = Lower.skin

    def setup(self):
        self.extra_contacts = {}
        self.posture = "fold"
        self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.init()
        self.place(0)
        self.construct()
        update()

    def set_hips(self, world, pitch=0, roll=0):
        self.p.set_pelvis(world, pitch_deg=pitch, roll_deg=roll)
        self.rig.location += world - hips(self)
        update()

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        for side, _ in SIDES:
            for part in ("hand.", "fore."):
                pen["thigh / " + part + side] = (
                    patches["leg." + side].overlap(patches[part + side]) * 1000
                )
        pen["foot pair"] = patches["foot.L"].overlap(patches["foot.R"]) * 1000

    def camera(self, scene):
        frame_station(scene, self.eye, self.focus, 73)

    def footing(self, y0, y1, w=0.619):
        pf = self.pf
        pf.box(
            "Foot beam",
            (0.081, abs(y1 - y0) + 0.065, 0.058),
            (0, (y0 + y1) * 0.5, 0.031),
        )
        for y in (y0, y1):
            pf.box("Cross member", (w, 0.068, 0.061), (0, y, 0.031))
            for s in (-1, 1):
                pf.box(
                    "End cap",
                    (0.077, 0.081, 0.031),
                    (s * (w * 0.5 - 0.036), y, 0.016),
                    mat="rubber",
                )


class Extension(Station):
    def init(self):
        self.single = self.mode == "unilateral"
        self.active = SIDES[:1] if self.single else SIDES
        self.steep = not any("45" in s for s in self.ex.steps)
        if self.steep:
            self.posture = "ears"
        self.start = 66 if self.steep else 45
        self.end = 163 if self.steep else 129
        self.base = rot(self.start)
        self.center = Z * (1.113 if self.steep else 0.929)
        self.ankles = {
            side: self.center + self.base @ Vector((s * 0.122, 0.018, -0.806))
            for side, s in SIDES
        }
        if self.single:
            self.ankles["R"] = self.center + self.base @ Vector((-0.207, 0.223, -0.704))
        self.eye = (
            4.86,
            2.87 if not self.single else 3.715,
            1.658 if self.steep else 1.901,
        )
        self.focus = (0, 0.066, 0.697)

    def place(self, u):
        pitch = self.start + (self.end - self.start) * u
        self.set_hips(self.center, pitch)
        self.p.set_spine(head_pitch_deg=-5 * u)
        for side, s in SIDES:
            free = self.single and side == "R"
            bent_leg(
                self.p,
                side,
                self.ankles[side],
                self.base @ Vector((s * 0.15, -1, 0)),
                self.start + (23 if free else 0),
                0.025,
            )
        update()

    def arms(self, u):
        if not self.steep:
            return super().arms(u)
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
                self.joint("head") + basis @ Vector((s * 0.107, 0.012, 0.025)),
                basis @ unit(s, 0.18, 0),
                basis @ unit(-0.24 * s, 0.07, 1),
                basis @ unit(-s, 0, 0),
                True,
            )

    def construct(self):
        pf = self.pf
        center = self.center
        m = self.base

        def to_world(x, y, z):
            return center + m @ Vector((x, y, z))

        a = self.ankles["L"]
        leg = self.skin("leg.L")
        local = (leg - np.array(center)) @ np.array(m)
        strip = local[(local[:, 2] < -0.161) & (local[:, 2] > -0.296)]
        py = float(strip[:, 1].min()) - 0.05
        for side, s in SIDES:
            pad = pf.pad(
                "Thigh block",
                (0.197, 0.097, 0.131),
                to_world(s * 0.115, py, -0.23),
                (self.start, 0, 0),
            )
            self.extra_contacts["hip." + side] = ("leg." + side, pad)
        arm = to_world(0, py - 0.075, -0.273)
        pf.place_frame_bar("Hip bracket", arm - X * 0.206, arm + X * 0.206, 0.039)
        foot = self.skin("foot.L")
        z = float(((foot - np.array(center)) @ np.array(m))[:, 2].min()) - 0.025
        x = 0.124 if self.single else 0
        width = 0.211 if self.single else 0.45
        platform = pf.box(
            "Tread",
            (width, 0.302, 0.048),
            to_world(x, -0.061, z),
            (self.start, 0, 0),
            "frame_mid",
        )
        stop = a + m @ Z * 0.081
        off = tangent(leg, stop, m @ Z, m @ Y, 0.063)
        post = stop + m @ Y * off
        post.x = x
        roll = pf.cyl(
            "Heel stop", 0.063, width + 0.019, post, (0, 90, 0), "pad", 48, 0.006
        )
        for side, _ in self.active:
            self.extra_contacts["roller." + side] = ("leg." + side, roll)
            self.extra_contacts["tread." + side] = ("foot." + side, platform)
        axle = post.copy()
        axle.x = 0.255
        block = to_world(0.255, -0.046, z - 0.033)
        pf.place_frame_bar("Bearing", post, axle, 0.018, "steel")
        pf.place_frame_bar("Heel stay", axle, block, 0.022)
        root = to_world(0, -0.046, z - 0.033)
        pf.place_frame_bar("Tread brace", block, root, 0.027)
        self.footing(-0.15, root.y + 0.09)
        pf.place_frame_bar("Foot post", root, (0, root.y, 0.032), 0.04)
        pf.place_frame_bar("Hip post", arm, (0, arm.y + 0.201, 0.037), 0.044)
        pf.place_frame_bar("Brace", (0, arm.y + 0.137, 0.235), root, 0.027)

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        contact["hip axis"] = 1000 * (self.center - hips(self)).length
        if self.steep:
            for side, _ in SIDES:
                b = patches["head"].bvh
                contact["fingers / ear." + side] = (
                    min(b.find_nearest(a)[3] for a in p[ids["hand." + side]]) * 1000
                )
        if self.single:
            contact["free ankle"] = (
                1000 * (self.joint("foot", "R") - self.ankles["R"]).length
            )
