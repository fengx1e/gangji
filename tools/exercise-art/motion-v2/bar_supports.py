"""Accessory bar work: forefoot pivot, raised knee, and padded hip drive."""

from math import pi, radians, sin

import numpy as np
from bar_legs import ShoulderLoad
from bar_motion import BarRig
from batch_templates import bent_leg, unit
from hip_extension import HipExtension
from mathutils import Vector
from qa_check import geometry, segmentation, signed
from rigging import SIDES, lock
from studio import frame_camera, update
from variants import patch


class Calf(ShoulderLoad):
    def leg_setup(self):
        self.fixed = dict.fromkeys(self.fixed, False)
        self.stop = self.gear.platform(0.103, -0.218, (0.54, 0.155))
        self.fit = []
        for t in np.linspace(0, 1, 9):
            self.place(t)
            self.fit.append(
                0.001 - float(signed(patch(self, "foot.L"), self.stop).min())
            )
        self.extra_contacts = {"toes." + s: ("foot." + s, self.stop) for s, _ in SIDES}

    def place(self, u):
        tilt = -19 + 46 * u
        correction = (
            np.interp(u, np.linspace(0, 1, 9), self.fit) if len(self.fit) == 9 else 0
        )
        rise = 0.158 * sin(radians(tilt)) + correction
        self.p.set_pelvis((0, 0.035 - 0.044 * u, 0.864 + 0.103 + rise))
        self.ankle_targets = {}
        for side, s in SIDES:
            a = Vector(
                (
                    s * self.width,
                    -0.038 - 0.067 * sin(radians(tilt)),
                    0.103 + 0.071 + rise,
                )
            )
            self.ankle_targets[side] = a
            bent_leg(self.p, side, a, unit(s * 0.11, -1, 0), tilt)

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], None

    def camera(self, scene):
        frame_camera(scene, (4.35, 3.61, 1.12), (0, 0.02, 0.926), 4.33, 65)


class Step(ShoulderLoad):
    def leg_setup(self):
        self.fixed["R"] = False
        self.h = 0.326
        self.ankles = {
            "L": Vector((0.106, -0.38, self.h + 0.068)),
            "R": Vector((-0.106, -0.041, 0.068)),
        }
        self.foot_floor["L"] = self.h
        self.gear.platform(self.h, -0.445, (0.674, 0.348))

    def place(self, u):
        self.p.set_pelvis(
            (0.064 * u, 0.017 - 0.342 * u, 0.832 + self.h * u + 0.03 * u),
            pitch_deg=12 * sin(pi * u),
        )
        self.ankle_targets = {
            "L": self.ankles["L"].copy(),
            "R": self.ankles["R"]
            + Vector((0.015 * u, -0.677 * u**3.5, 0.714 * u + 0.076 * sin(pi * u))),
        }
        for side, s in SIDES:
            bent_leg(
                self.p, side, self.ankle_targets[side], unit(0.08 * s, -1, 0.03), 0
            )

    def foot_measurements(self, u, side):
        return self.foot_anchors[
            side
        ], self.h if side == "L" else 0 if u < 0.001 else None

    def camera(self, scene):
        frame_camera(scene, (4.84, -2.54, 1.31), (0, -0.258, 1.025), 4.76, 66)


class Bridge(BarRig):
    place = HipExtension.place
    legs = HipExtension.legs

    def setup(self):
        self.half = 0.29
        self.radius = 0.182
        self.single = False
        self.raised = False
        self.crossed = False
        self.floor_back = self.params["lower_variant"] == "bridge"
        self.base = 0 if self.floor_back else 0.4
        if self.floor_back:
            self.pf.box(
                "Exercise mat", (0.716, 1.61, 0.014), (0, 0.054, -0.007), mat="pad"
            )
        self.pivot = Vector((0, 0.403, self.base + 0.124))
        self.ankles = {s: Vector((d * 0.142, -0.45, 0.067)) for s, d in SIDES}
        if not self.floor_back:
            self.chest_pad = self.pf.pad(
                "Bench pad", (0.744, 0.25, 0.069), (0, 0.505, self.base - 0.0345)
            )
            for d in (-1, 1):
                self.pf.box(
                    "Bench riser", (0.072, 0.16, 0.33), (d * 0.266, 0.505, 0.165)
                )
        self.place(0)
        sub = self.body.modifiers["Subdivision"]
        old, sub.levels = sub.levels, sub.render_levels
        mesh, p = geometry(self.body)
        ids, _ = segmentation(self.body, mesh)
        for side, s in SIDES:
            self.ankles[side].z += 0.002 - float(p[ids["foot." + side], 2].min())
        self.fit = []
        self.pad_radius = 0.042
        for u in np.linspace(0, 1, 11):
            self.place(u)
            for _ in range(2):
                _, p = geometry(self.body)
                back = p[ids["trunk"]]
                contact = (
                    back[:, 2] if self.floor_back else signed(back, self.chest_pad)
                )
                self.rig.location.z += 0.0015 - float(contact.min())
                update()
            self.legs()
            _, p = geometry(self.body)
            y = self.load_y(u)
            pts = p[np.concatenate([ids[k] for k in ("trunk", "leg.L", "leg.R")])]
            dy = pts[:, 1] - y
            sel = (np.abs(pts[:, 0]) < 0.22) & (abs(dy) < self.pad_radius)
            z = float((pts[sel, 2] + np.sqrt(self.pad_radius**2 - dy[sel] ** 2)).max())
            self.fit.append((u, self.rig.location.z, z + 0.0015))
        sub.levels = old
        self.place(0)
        self.feet = {s: lock(self.p, self.pf, "foot." + s) for s, _ in SIDES}

    def equipment(self):
        super().equipment()
        self.bell = self.bar
        self.pf.cyl(
            "Hip cushion",
            self.pad_radius,
            0.438,
            (0, 0, 0),
            (0, 90, 0),
            mat="pad",
            parent=self.bar,
        )

    def sample(self, u):
        self.place(u)
        self.bar.location = (
            0,
            self.load_y(u),
            np.interp(u, [x[0] for x in self.fit], [x[2] for x in self.fit]),
        )
        for side, s in SIDES:
            self.reach(
                side, self.axis(side), unit(0, -1, -0.36), unit(0.98 * s, 0.18, 0.37)
            )
        return [self.bar, *self.goals.values()]

    def measure(self, u, p, ids, patches, pen, contact):
        # A shaft anywhere on the chest can touch the skin too. Check its
        # projection along the hip crease, and make sure it rises with the hip.
        hip = self.joint("upperleg01")
        y = self.bar.location.y - hip.y
        contact["hip crease reach"] = 1000 * max(0, y - 0.048, -0.123 - y)
        if not self.floor_back:
            contact["pad height over pelvis"] = 1000 * max(
                0, self.bar.location.z - hip.z - 0.245
            )

    def load_y(self, u):
        return self.p.bone_world_head("root").y + (
            0.046 if self.floor_back else 0.025 - 0.181 * (1 - u)
        )

    def foot_measurements(self, u, side):
        return self.feet[side], 0

    def camera(self, scene):
        frame_camera(scene, (3.31, -3.77, 1.124), (0, -0.042, 0.416), 4.01, 70)
