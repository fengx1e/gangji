"""Shoulder or palm supported hip extension on a flat floor."""

from math import pi, sin, sqrt

import numpy as np
from bar_power import window
from batch_templates import bent_leg, unit
from freebody import FreeBody, flat_frame, rot, spread_hand
from mathutils import Vector
from qa_check import geometry, segmentation
from rigging import SIDES
from studio import frame_camera, update


def bridge(ex):
    return Table if ex.params.get("cycle") == "pulse" else Bridge


class Bridge(FreeBody):
    open_palm = True
    floor_back = True

    def setup(self):
        self.frog = self.params.get("leg_shape") == "frog"
        self.single = self.mode == "unilateral"
        if not self.frog:
            self.balanced = tuple(window(i, 0, 26, 56, 89) for i in range(90))
        if self.single:
            self.fixed["R"] = False
            self.foot_floor["R"] = None
        self.pivot = Vector((0, 0.407, 0.124))
        self.ankles = {
            side: Vector(
                (
                    s * (0.071 if self.frog else 0.162),
                    -0.331 if self.frog else -0.529,
                    0.067,
                )
            )
            for side, s in SIDES
        }
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        self.fit = []
        self.neck = 0.0
        self.place(0)
        sub = self.body.modifiers["Subdivision"]
        old, sub.levels = sub.levels, sub.render_levels
        mesh, xyz = geometry(self.body)
        ids, _ = segmentation(self.body, mesh)
        for side, s in SIDES:
            if self.fixed[side]:
                self.ankles[side].z += 0.0005 - float(xyz[ids["foot." + side], 2].min())
        for u in np.linspace(0, 1, 11):
            self.place(float(u))
            for _ in range(7):
                self.arms(u)
                update()
                _, xyz = geometry(self.body)
                dz = 0.0018 - float(xyz[ids["trunk"], 2].min())
                self.p.rig.location.z += dz
                self.neck += 365 * (0.0016 - dz - float(xyz[ids["head"], 2].min()))
                self.p.set_spine(head_pitch_deg=self.neck)
                update()
            self.fit.append((u, self.p.rig.location.z, self.neck))
        sub.levels = old
        self.ground_contacts = ["hand.L", "hand.R", "head", "trunk"]

    def place(self, u):
        pitch = -90 - (23 if self.frog else 28) * u
        direction = rot(pitch) @ unit(0, 0, 1)
        self.p.set_pelvis(self.pivot - direction * 0.408, pitch_deg=pitch)
        self.p.set_spine(head_pitch_deg=self.neck)
        if len(self.fit) == 11:
            time, z, neck = np.array(self.fit).T
            self.rig.location.z = float(np.interp(u, time, z))
            self.p.set_spine(head_pitch_deg=float(np.interp(u, time, neck)))
            update()
        self.ankle_targets = {}
        for side, s in SIDES:
            a = self.ankles[side].copy()
            if side == "R" and self.single:
                a = Vector((-0.197, -0.527, 0.345 + 0.105 * u))
            bent_leg(
                self.p,
                side,
                a,
                unit(
                    (1 if self.frog else 0.075) * s, -0.122, 0.519 if self.frog else 1
                ),
                0,
                0.038,
            )
            if self.frog:
                b = self.p.pose["foot." + side]
                m = self.rig.matrix_world @ b.matrix
                new = (rot(77 * s, "Y") @ m.to_3x3()).to_4x4()
                new.translation = m.translation
                b.matrix = self.rig.matrix_world.inverted() @ new
                update()
            self.ankle_targets[side] = a

    def arms(self, u):
        for side, s in SIDES:
            m = flat_frame(s, 1)
            self.palm(
                side,
                (0.341 * s, 0.024, 0.0274),
                unit(s, 0.13, 0.162),
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )

    def measure(self, u, p, ids, patches, pen, contact):
        if self.frog:
            gap = float(p[ids["foot.L"], 0].min() - p[ids["foot.R"], 0].max())
            contact["soles"] = abs(gap) * 1000
            pen["sole / sole"] = max(0, -gap) * 1000

    def camera(self, scene):
        frame_camera(
            scene,
            (3.27, -4.96, 2.94) if self.frog else (5.73, -1.395, 1.59),
            (0, 0.018, 0.27),
            3.07,
            69,
        )


class Table(FreeBody):
    open_palm = True
    balanced = "circuit"
    poses = (1, 14, 31)
    ground_contacts = ("hand.L", "hand.R")

    def setup(self):
        self.ankles = {side: Vector((s * 0.135, -0.431, 0.067)) for side, s in SIDES}
        for side, s in SIDES:
            spread_hand(self.p, side, s)

    def place(self, u):
        t = (
            window(u, 0, 0.306, 0.745, 0.999)
            - 0.124 * sin(pi * 2 * max(0, min(1, (u - 0.306) / 0.439))) ** 2
        )
        self.p.set_pelvis((0, 0.038, 0.115 + 0.354 * t), pitch_deg=-33 - 56 * t)
        self.p.set_spine(head_pitch_deg=13 + 12 * t)
        sh = self.joint("upperarm01", "L")
        self.rig.location.z += (
            0.0274 + sqrt(0.480**2 - (sh.x - 0.262) ** 2 - (sh.y - 0.421) ** 2) - sh.z
        )
        update()
        for side, s in SIDES:
            bent_leg(
                self.p, side, self.ankles[side], unit(0.09 * s, -0.254, 1), 0, 0.056
            )

    def arms(self, u):
        for side, s in SIDES:
            m = flat_frame(s, 18)
            self.palm(
                side,
                (0.262 * s, 0.421, 0.0274),
                unit(0.81 * s, 1, 0.04),
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )

    def camera(self, scene):
        frame_camera(scene, (5.16, -2.02, 1.44), (0, 0.02, 0.395), 3.15, 68)
