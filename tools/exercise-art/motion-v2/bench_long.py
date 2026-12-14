"""Body-supported extensions and bracing against a flat bench."""

from math import cos, radians, sin

import numpy as np
from assemblies import RADIUS, THICKNESS, Grip
from bar_power import window
from batch_templates import bent_leg, unit
from floor_sit import Mat
from freebody import FreeBody, flat_frame, rot, spread_hand
from hand_grip import _palm_frame_in_wrist_local, apply_anatomical_grip
from mathutils import Vector
from qa_check import signed
from rigging import SIDES, palm_rotation, solve, wrist_goal
from studio import frame_camera, update
from variants import patch


def support(t, h, width, y0, y1):
    pf = t.pf
    t.chest_pad = pf.pad(
        "Bench top", (width, y1 - y0, 0.064), (0, (y0 + y1) / 2, h - 0.032)
    )
    pf.box(
        "Rail underside", (0.078, y1 - y0 - 0.056, 0.046), (0, (y0 + y1) / 2, h - 0.087)
    )
    for j in (0.19, 0.79):
        y = y0 + j * (y1 - y0)
        pf.box("Bench foot", (0.517, 0.089, 0.045), (0, y, 0.0225))
        pf.box("Stand", (0.079, 0.081, h - 0.109), (0, y, (h - 0.109) * 0.5))


class Rails(FreeBody):
    def handles(self, y, h, x, depth=0.345):
        self.grasp = {}
        for side, s in SIDES:
            pos = Vector((s * x, y, h))
            holder = self.pf.empty("Side support." + side, pos)
            rail = self.pf.cyl("Grip", RADIUS, depth, rot=(90, 0, 0), parent=holder)
            for k in (-1, 1):
                v = pos + Vector((0, k * (depth / 2 - 0.012), 0))
                self.pf.place_frame_bar(
                    "Grip mount", v, v + Vector((-s * 0.117, 0, 0)), 0.016
                )
            self.goals[side] = wrist_goal(self.p, self.pf, side, holder)
            self.gear.grips[side] = Grip(holder, rail, holder)
            apply_anatomical_grip(self.rig, side, RADIUS, style="pulldown")
            _, v, w, c = _palm_frame_in_wrist_local(self.rig, side)
            self.grasp[side] = (pos, c + v * 0.004 + w * (RADIUS + THICKNESS))

    def grab(self, side, s, axis, fingers, pole):
        pos, offset = self.grasp[side]
        turn = palm_rotation(self.rig, side, axis, fingers, s)
        wrist = pos - turn @ offset
        solve(self.p, side, wrist, turn, pole)
        target = self.goals[side]
        target.location = wrist - pos
        target.rotation_mode = "QUATERNION"
        target.rotation_quaternion = turn.to_quaternion()


class Prone(Rails):
    def setup(self):
        self.neck = self.ex.motion == "颈部"
        self.fixed = dict.fromkeys(self.fixed, self.neck)
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.height = 0.51 if self.neck else 0.812
        self.h = self.height + 0.162
        if self.neck:
            support(self, self.height, 0.809, -0.489, 0.694)
            self.open_palm = True
            for side, s in SIDES:
                spread_hand(self.p, side, s)
            self.extra_contacts = {
                "forearm." + side: ("fore." + side, self.chest_pad) for side, _ in SIDES
            }
        else:
            support(self, self.height, 0.384, -0.917, -0.112)
            self.handles(-0.708, self.height - 0.042, 0.287)
        for _ in range(3):
            self.place(0.0)
            self.h += 0.0008 - float(signed(patch(self, "trunk"), self.chest_pad).min())

    def place(self, u):
        self.p.set_pelvis((0, 0, self.h), pitch_deg=90)
        self.p.set_spine(head_pitch_deg=39 * (1 - u) if self.neck else -17)
        self.ankle_targets = {}
        for side, s in SIDES:
            hip = self.joint("upperleg01", side)
            a = radians(0 if self.neck else -76 + 76 * u)
            point = hip + Vector((0, cos(a), sin(a))) * 0.808
            self.ankle_targets[side] = point
            bent_leg(
                self.p,
                side,
                point,
                unit(0.028 * s, sin(a), -cos(a)),
                90 if self.neck else 26 + 65 * u,
                0.043,
            )

    def arms(self, u):
        for side, s in SIDES:
            if self.neck:
                m = flat_frame(s, -16)
                self.palm(
                    side,
                    Vector((s * 0.297, -0.517, self.height + 0.03)),
                    unit(s * 0.92, 0.794, -0.499),
                    m @ unit(0, -1, 0),
                    m @ unit(0, 0, -1),
                    True,
                )
            else:
                self.grab(
                    side,
                    s,
                    unit(0, 1, 0),
                    unit(-s * 0.31, 0, -1),
                    unit(0.834 * s, 1, 0.56),
                )

    def camera(self, scene):
        frame_camera(
            scene,
            (5.946, -1.409, 1.232) if self.neck else (5.532, -2.287, 1.573),
            (0, 0.064 if self.neck else -0.033, 0.509 if self.neck else 0.602),
            3.926 if self.neck else 4.371,
            68,
        )


class Hollow(Mat):
    def setup(self):
        self.home = 0.423
        super().setup()
        self.floor_back = False
        support(self, self.home, 0.404, -0.254, 0.784)

    def spine(self, u):
        super().spine(u)
        self.rig.location.z += self.home
        update()

    def measure(self, u, p, ids, patches, pen, contact):
        v = p.copy()
        v[:, 2] -= self.home
        super().measure(u, v, ids, patches, pen, contact)

    def camera(self, scene):
        frame_camera(scene, (5.671, -1.183, 1.511), (0, 0.148, 0.404), 5.123, 68)


class Seated(Rails):
    def setup(self):
        self.neck = self.ex.motion == "颈部"
        self.height = 0.429
        self.h = 0.522
        if self.neck:
            self.balanced = "circuit"
            self.poses = (1, 23, 68)
            support(self, self.height, 0.458, -0.184, 0.552)
            self.ankles = {
                side: Vector((s * 0.148, -0.431, 0.067)) for side, s in SIDES
            }
        else:
            self.balanced = tuple(window(i, 0, 26, 56, 89) for i in range(90))
            self.poses = (1, 14, 33)
            self.fixed = dict.fromkeys(self.fixed, False)
            self.foot_floor = dict.fromkeys(self.fixed, None)
            self.skin_patches = ("foot.L", "foot.R", "leg.L", "leg.R")
            support(self, self.height, 0.381, -0.107, 0.762)
            self.handles(0.085, self.height + 0.017, 0.247)
        self.fit = []
        for u in np.linspace(0, 1, 9):
            self.place(u)
            for _ in range(2):
                self.rig.location.z += 0.001 - float(
                    signed(patch(self, "trunk"), self.chest_pad).min()
                )
                update()
            self.fit.append(self.rig.location.z)

    def place(self, u):
        self.p.set_pelvis((0, 0, self.h), pitch_deg=0 if self.neck else -30 + 15 * u)
        self.p.set_spine(
            flex_x_deg=0 if self.neck else 9 + 24 * u,
            head_pitch_deg=0 if self.neck else 13,
        )
        if self.neck:
            a = 33 * (window(u, 0, 0.161, 0.341, 0.5) - window(u, 0.5, 0.661, 0.841, 1))
            for b, w in zip(
                ("neck01", "neck02", "neck03", "head"), (0.22, 0.257, 0.266, 0.257)
            ):
                self.p.pose[b].rotation_quaternion = rot(w * a, "Z").to_quaternion()
            update()
        if len(self.fit) == 9:
            self.rig.location.z = float(np.interp(u, np.linspace(0, 1, 9), self.fit))
            update()
        self.ankle_targets = {}
        for side, s in SIDES:
            if self.neck:
                a = self.ankles[side]
            else:
                hip = self.joint("upperleg01", side)
                thigh = rot(-6 - 43 * u) @ unit(-0.057 * s, -1, 0)
                shin = rot(5 + 69 * u) @ unit(-0.018 * s, -1, 0)
                a = hip + self.p.upper_leg_len * thigh + self.p.lower_leg_len * shin
            self.ankle_targets[side] = a
            bent_leg(
                self.p,
                side,
                a,
                unit(0.033 * s, -0.157, 1),
                0 if self.neck else -37 + 32 * u,
                0.046,
            )

    def arms(self, u):
        for side, s in SIDES:
            if self.neck:
                self.loose(side, s, "sides")
            else:
                self.grab(
                    side,
                    s,
                    unit(0, 1, 0),
                    unit(-s * 0.099, 0, -1),
                    unit(0.754 * s, 1, -0.142),
                )

    def measure(self, u, p, ids, patches, pen, contact):
        if not self.neck:
            for part in ("leg", "foot"):
                pen[part + "s"] = 1000 * patches[part + ".L"].overlap(
                    patches[part + ".R"]
                )

    def camera(self, scene):
        frame_camera(
            scene,
            (0.763, -5.461, 1.065) if self.neck else (5.578, -2.518, 1.666),
            (0, 0 if self.neck else -0.134, 0.622 if self.neck else 0.559),
            3.656 if self.neck else 4.075,
            68,
        )
