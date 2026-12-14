"""Bench-supported hip and trunk motion, fitted on the evaluated skin."""

from math import cos, pi

import numpy as np
from batch_templates import bent_leg, unit
from freebody import FreeBody, rot, spread_hand
from mathutils import Vector
from qa_check import signed
from rigging import SIDES
from studio import frame_camera, update
from variants import patch


def squeeze(t):
    return 0.5 - 0.5 * cos(pi * max(0, min(t / 25, 1, (89 - t) / 34)))


class Thrust(FreeBody):
    open_palm = True
    balanced = tuple(squeeze(t) for t in range(90))
    poses = (1, 14, 36)

    def setup(self):
        self.single = self.params["foot_contact"] == "one_foot_floor"
        if self.single:
            self.fixed["R"] = False
            self.foot_floor["R"] = None
        self.chest_pad = self.pf.pad(
            "Shoulder pad", (0.897, 0.255, 0.069), (0, 0.505, 0.3655)
        )
        for sign in (-1, 1):
            self.pf.box(
                "Bridge riser", (0.072, 0.16, 0.33), (sign * 0.322, 0.505, 0.165)
            )
            self.pf.box("Crossbar", (0.077, 0.369, 0.036), (sign * 0.322, 0.505, 0.018))
        self.pivot = Vector((0, 0.403, 0.524))
        self.ankles = {
            "L": Vector((0.136, -0.464, 0.067)),
            "R": Vector((-0.146, -0.643, 0.054)),
        }
        self.fit = []
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        self.place(0)
        for side, s in SIDES:
            if self.fixed[side]:
                self.ankles[side].z += 0.0005 - float(
                    patch(self, "foot." + side)[:, 2].min()
                )
        for h in np.linspace(0, 1, 11):
            self.place(h)
            for _ in range(2):
                self.rig.location.z += 0.0008 - float(
                    signed(patch(self, "trunk"), self.chest_pad).min()
                )
                update()
            self.fit.append((h, self.rig.location.z))

    def place(self, u):
        pitch = -43 - 49 * u
        self.p.set_pelvis(
            self.pivot - rot(pitch) @ Vector((0, 0, 0.408)), pitch_deg=pitch
        )
        self.p.set_spine(head_pitch_deg=12 + 16 * u)
        if len(self.fit) == 11:
            self.rig.location.z = float(np.interp(u, *np.asarray(self.fit).T))
            update()
        self.ankle_targets = {}
        for side, s in SIDES:
            point = (
                self.ankles[side]
                if not (s < 0 and self.single)
                else Vector((-0.189, -0.481, 0.289 + 0.181 * u))
            )
            bent_leg(
                self.p,
                side,
                point,
                unit(s * 0.076, -0.1, 1),
                0 if s > 0 else -24 if self.single else -29,
            )
            self.ankle_targets[side] = point

    def arms(self, u):
        m = self.rig.matrix_world.to_3x3()
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            wrist = sh + m @ Vector(
                (-s * 0.232, -0.169 - 0.013 * s, -0.106 + 0.058 * s)
            )
            self.palm(
                side,
                wrist,
                m @ unit(s * 0.789, -0.218, -1),
                m @ unit(-s * 0.95, 0.085, 0.258),
                m @ unit(0, 1, 0),
            )

    def camera(self, scene):
        frame_camera(scene, (-5.348, -2.384, 1.384), (0, -0.058, 0.462), 3.813, 70)


class Decline(FreeBody):
    open_palm = True

    def setup(self):
        self.short = self.params["core_variant"] != "sit_up"
        if self.short:
            self.balanced = tuple(squeeze(t) for t in range(90))
            self.poses = (1, 14, 38)
        self.tilt = self.params["bench_angle_deg"]
        self.m = rot(self.tilt)
        self.origin = Vector((0, 0, 0.417))
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.chest_pad = self.pf.pad(
            "Decline pad",
            (0.396, 1.19, 0.074),
            self.pos(0.206, -0.037),
            (self.tilt, 0, 0),
        )
        for y in [-0.286, 0.673]:
            pos = self.pos(y, -0.087)
            self.pf.box(
                "Incline upright", (0.065, 0.068, pos.z), (0, pos.y, pos.z * 0.5)
            )
            self.pf.box("Stabilizer", (0.59, 0.103, 0.047), (0, pos.y, 0.0235))
        self.pf.box(
            "Seat rail",
            (0.07, 1.52, 0.058),
            self.pos(-0.031, -0.105),
            (self.tilt, 0, 0),
        )
        self.h = 0.039
        for side, s in SIDES:
            self.ankles[side] = self.pos(-0.737, 0.073) + Vector((s * 0.112, 0, 0))
            spread_hand(self.p, side, s)
        for _ in range(3):
            self.place(0)
            self.h += 0.001 - float(signed(patch(self, "trunk"), self.chest_pad).min())
        self.place(0)
        self.extra_contacts = {}
        ankle = self.ankles["L"]
        # Fit each transverse roller to the front of the ankle.
        verts = patch(self, "foot.L")
        r = 0.059
        if self.short:
            y = ankle.y - 0.093
            within = verts[np.abs(verts[:, 1] - y) < r]
            z = (
                float(np.max(within[:, 2] + np.sqrt(r * r - (within[:, 1] - y) ** 2)))
                + 0.0007
            )
        else:
            z = ankle.z + 0.03
            within = verts[np.abs(verts[:, 2] - z) < r]
            y = (
                float(np.min(within[:, 1] - np.sqrt(r * r - (within[:, 2] - z) ** 2)))
                - 0.001
            )
        self.pf.place_frame_bar(
            "Roller mast", self.pos(-0.744, -0.102), (0, y, z), 0.021
        )
        self.pf.cyl("Roller pin", 0.016, 0.536, (0, y, z), rot=(0, 90, 0))
        for side, s in SIDES:
            roller = self.pf.cyl(
                "Ankle pad",
                r,
                0.178,
                (s * 0.134, y, z),
                rot=(0, 90, 0),
                mat="pad",
                bevel=0.007,
            )
            self.extra_contacts["instep." + side] = ("foot." + side, roller)

    def pos(self, y, z):
        return self.origin + self.m @ Vector((0, y, z))

    def place(self, u):
        self.p.set_pelvis(
            self.pos(0, self.h), pitch_deg=self.tilt - 90 - (13 if self.short else 0)
        )
        self.p.set_spine(
            flex_x_deg=9 + 40 * u if self.short else 2 + 61 * u,
            head_pitch_deg=4 + 8 * u,
        )
        if self.short:
            for j, w in enumerate((-10, 10, 27.2, 5 + 17 * u, -1 + 17 * u)):
                self.p.pose["spine0" + str(5 - j)].rotation_quaternion = rot(
                    w
                ).to_quaternion()
            update()
        self.ankle_targets = self.ankles
        for side, s in SIDES:
            bent_leg(
                self.p,
                side,
                self.ankles[side],
                unit(0.073 * s, 0.18, 1),
                -23 if self.short else -76,
                0,
            )

    def arms(self, u):
        m = (
            rot((31.2 + 34 * u if self.short else 2 + 61 * u) * 0.96)
            @ self.rig.matrix_world.to_3x3()
        )
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            self.palm(
                side,
                sh
                + m
                @ Vector(
                    (
                        -s * 0.232,
                        (-0.196 if self.short else -0.169) - 0.013 * s,
                        -0.106 + 0.058 * s,
                    )
                ),
                m @ unit(s * 0.95, -0.754, -1)
                if self.short
                else m @ unit(s * 0.789, -0.218, -1),
                m @ unit(-s * 0.95, 0.085, 0.258),
                m @ unit(0, 1, 0),
            )

    def camera(self, scene):
        frame_camera(
            scene,
            (5.67, -0.819, 0.844) if self.short else (5.348, -2.134, 1.774),
            (0, -0.019, 0.561),
            4.19,
            69,
        )

    def measure(self, u, p, ids, patches, pen, contact):
        if self.short:
            local = (p[ids["trunk"]] - np.array(self.origin)) @ np.array(self.m)
            for i in range(5):
                y = 0.045 + 0.033 * i
                strip = local[(local[:, 1] >= y) & (local[:, 1] < y + 0.033)]
                contact[f"lumbar strip {i}"] = 1000 * abs(float(strip[:, 2].min()))
