"""Shared foot, roller, handhold and driven resistance hardware for leg stations."""

from math import cos, sin

import numpy as np
from assemblies import RADIUS, Grip
from bar_power import window
from lever_frame import Station, frame_station
from mathutils import Vector
from qa_check import geometry, segmentation
from rigging import SIDES, palm_rotation


def lower_template(ex):
    if ex.motion in ("踝部屈伸", "耸肩"):
        from lower_calf import Calf

        return Calf
    if ex.motion == "臀推/桥":
        from lower_hip import Thrust

        return Thrust
    if ex.motion == "髋外展/内收":
        from lower_splay import HipPair

        return HipPair
    if ex.motion in ("腿弯举", "腿屈伸", "后踢腿"):
        from lower_knee import Knee

        return Knee
    return None


class Lower(Station):
    """A unilateral working leg can have two supporting hands and a common crank."""

    eye = (4.33, -4.05, 1.33)
    focus = (0, -0.13, 0.68)

    def configure(self):
        self.single = self.one
        self.one = False
        self.hands = SIDES
        self.grab = {}
        self.fixed = dict.fromkeys(self.fixed, False)
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.ankle_targets = {}
        self.travel_curve = None
        if any("停1秒" in step for step in self.ex.steps):
            self.pause()
        self.init_pose()

    def pause(self):
        self.balanced = tuple(window(i, 0, 24, 54, 88) for i in range(90))
        self.poses = (1, 13, 38)

    def skin(self, *regions):
        sub = self.body.modifiers["Subdivision"]
        old, sub.levels = sub.levels, sub.render_levels
        try:
            m, p = geometry(self.body)
            if not hasattr(self, "skin_ids"):
                self.skin_ids, _ = segmentation(self.body, m)
            return p[np.concatenate([self.skin_ids[key] for key in regions])]
        finally:
            sub.levels = old

    def progress(self, key, u):
        if key == "central" and self.travel_curve is not None:
            return float(np.interp(u, *self.travel_curve))
        return u

    def drive(self, pivot, sweep, arm=0.241, tower_y=None, radius=0.156):
        """Load a crank at the far side of the contact roller, centered about horizontal."""
        from math import copysign

        p = Vector(pivot)
        r = self.rocker("central", p, sweep)
        self.hub(p)
        self.pf.box("Pivot stand", (0.061, 0.073, p.z), (p.x, p.y, p.z * 0.5))
        self.pf.box("Far shoe", (0.09, 0.492, 0.054), (p.x, p.y, 0.027))
        self.pf.box(
            "Floor crossrail",
            (abs(p.x) + 0.133, 0.061, 0.057),
            (p.x * 0.5, p.y, 0.0285),
        )
        y = copysign(arm * cos(sweep * 0.5), sweep)
        z = -arm * sin(abs(sweep) * 0.5)
        s = 1 if p.x > 0 else -1
        end = (s * 0.115, y, z)
        outlet = (
            p.x + s * 0.115,
            p.y + y if tower_y is None else tower_y,
            max(0.175, p.z + z - 0.409),
        )
        self.effort(
            "central", s, end, end, outlet, (s, 0, 0), radius, max(1.5, p.z + 0.25)
        )
        if not self.plate:
            self.pf.place_frame_bar(
                "Stack outrigger",
                (p.x, p.y, 0.037),
                (outlet[0] + s * 0.211, outlet[1], 0.037),
                0.027,
            )
        return r

    def roller(self, r, center, width, radius, name="Load roller", stick=True):
        pf = self.pf
        local = Vector(center) - r.anchor
        pad = pf.cyl(name, radius, width, local, (0, 90, 0), "pad", 48, 0.008, r.root)
        r.track(pad)
        if stick:
            self.link(r, (0, 0, 0), (0, local.y, local.z), 0.026)
            outer = local.x + (1 if local.x > 0 else -1) * (width * 0.5 + 0.011)
            self.link(
                r, (0, local.y, local.z), (outer, local.y, local.z), 0.015, "steel"
            )
        return pad

    def rail(self, side, center, axis, finger, pole, length=0.22, support=None):
        pf = self.pf
        a = Vector(axis).normalized()
        c = Vector(center)
        tip = c + a * (length / 2)
        obj = pf.place_frame_bar(
            "Station grip", c - a * (length / 2), tip, RADIUS, "grip"
        )
        pin = pf.empty("Support hand." + side, c)
        self.gear.grips[side] = Grip(pin, obj, pin)
        self.grab[side] = (c, a, Vector(finger), Vector(pole))
        if support is not None:
            pf.place_frame_bar("Handle bracket", tip, support, 0.017)

    def side_grips(self, z, y=-0.107, x=0.263):
        for side, s in SIDES:
            self.rail(
                side,
                (s * x, y, z),
                (0, 1, 0),
                (-s * 0.19, 0, -1),
                (0.53 * s, 1, 0),
                0.213,
                (s * x, y + 0.106, z - 0.163),
            )
            self.pf.place_frame_bar(
                "Seat cleat", (s * x, y + 0.106, z - 0.163), (0, 0, z - 0.163), 0.019
            )

    def path(self, side, s, u):
        point, axis, finger, pole = self.grab[side]
        return point, axis, palm_rotation(self.rig, side, axis, finger, s), pole

    def locate(self, u, paths):
        return [r.move(self.progress(k, u)) for k, r in self.levers.items()]

    def camera(self, scene):
        frame_station(scene, self.eye, self.focus, 73)


def tangent_z(skin, y, radius, above=True):
    """Vertical coordinate of a cylinder just tangent to an evaluated patch."""
    d = skin[:, 1] - y
    take = np.abs(d) < radius
    if not take.any():
        raise ValueError("Roller outside contact patch")
    f = 1 if above else -1
    return f * (
        float((f * skin[take, 2] + np.sqrt(radius**2 - d[take] ** 2)).max()) + 0.0009
    )
